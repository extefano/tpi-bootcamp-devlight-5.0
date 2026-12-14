"""Tests exhaustivos del agente: control semántico, reintentos, caché TTL/LRU, historial, errores y bitácora."""

from __future__ import annotations

import json
from pathlib import Path

import psycopg

from nucleo import agente
from nucleo.agente import Resultado, _CacheRespuestas, _mensajes_historial, categorias_repetidas, registrar
from nucleo.config import Config
from nucleo.llm import ErrorLLM, RespuestaLLM

SQL_AGRUPADO = "SELECT anio_mes, SUM(x) FROM t GROUP BY fecha_key, anio_mes"


def _cfg(log_dir: str = "/tmp", max_reintentos: int = 1) -> Config:
    return Config("dsn", "dsn_mb", "model", "us-east-2", 500, 15, max_reintentos, 6, 400, log_dir)


def test_detecta_meses_y_booleanos_repetidos():
    filas = [("2017-01", 10.0), ("2017-01", 20.0), ("2017-02", 5.0)]
    msg = categorias_repetidas(SQL_AGRUPADO, ["anio_mes", "facturacion"], filas)
    assert msg and "anio_mes='2017-01'" in msg and "2 veces" in msg

    filas_bool = [(True, 10.0), (True, 20.0)]
    msg_bool = categorias_repetidas(SQL_AGRUPADO, ["es_tardia", "n"], filas_bool)
    assert msg_bool and "es_tardia=True" in msg_bool


def test_acepta_resultado_sin_repetidos_y_casos_excluidos():
    assert categorias_repetidas(SQL_AGRUPADO, ["anio_mes", "facturacion"], [("2017-01", 10.0), ("2017-02", 5.0)]) is None
    assert categorias_repetidas(SQL_AGRUPADO, ["anio_mes", "facturacion"], [("2017-01", 10.0)]) is None
    assert categorias_repetidas("SELECT a, b FROM t", ["a", "b"], [("a", 1.0), ("a", 2.0)]) is None
    assert categorias_repetidas(SQL_AGRUPADO, ["x", "y"], [(1.0, 2.0), (1.0, 2.0)]) is None
    assert categorias_repetidas(SQL_AGRUPADO, ["es_tardia", "n"], [(True, 1.0), (False, 2.0), (None, 3.0)]) is None


def test_cache_reutiliza_pregunta_independiente_y_evita_llamar_llm(monkeypatch):
    agente.limpiar_cache()
    llamadas = {"n": 0}

    class FakeLLM:
        def conversar(self, sistema, mensajes, herramienta, max_tokens=1500):
            llamadas["n"] += 1
            if herramienta["toolSpec"]["name"] == "responder":
                assert "<pregunta_usuario>" in mensajes[-1]["content"][0]["text"]
                return RespuestaLLM(
                    contenido=[],
                    tool_use={
                        "toolUseId": "t1",
                        "input": {
                            "tipo": "consulta",
                            "sql": "SELECT COUNT(*) AS pedidos FROM gold.hecho_pedidos",
                            "explicacion": "Cuenta pedidos.",
                            "supuestos": ["todos"],
                        },
                    },
                    tokens_in=100,
                    tokens_out=20,
                    stop_reason="tool_use",
                )
            return RespuestaLLM(
                contenido=[],
                tool_use={
                    "toolUseId": "t2",
                    "input": {"respuesta": "Hay 99441 pedidos.", "grafico": {"tipo": "ninguno"}},
                },
                tokens_in=50,
                tokens_out=10,
                stop_reason="tool_use",
            )

    monkeypatch.setattr(agente, "ejecutar_select", lambda *a, **kw: (["pedidos"], [(99441,)], False))
    cfg = _cfg()
    llm = FakeLLM()

    r1 = agente.responder("¿Cuántos pedidos hay?", [], cfg, llm)
    assert r1.tipo == "consulta"
    assert r1.desde_cache is False
    assert r1.pregunta == "¿Cuántos pedidos hay?"
    assert llamadas["n"] == 2

    r2 = agente.responder("  ¿cuántos   pedidos hay? ", [], cfg, llm)
    assert r2.tipo == "consulta"
    assert r2.desde_cache is True
    assert r2.pregunta == "  ¿cuántos   pedidos hay? "
    assert r2.tokens_in == 0 and r2.tokens_out == 0
    assert llamadas["n"] == 2

    # Con historial previo no usa caché
    r3 = agente.responder("¿Cuántos pedidos hay?", [r1], cfg, llm)
    assert r3.desde_cache is False
    assert llamadas["n"] == 4
    agente.limpiar_cache()


def test_cache_respuestas_respeta_ttl_y_eviccion_lru(monkeypatch):
    reloj = {"t": 100.0}
    monkeypatch.setattr(agente.time, "monotonic", lambda: reloj["t"])
    cache = _CacheRespuestas(ttl_s=10, max_entradas=2)

    cache.guardar("p1", Resultado(tipo="consulta", pregunta="p1", respuesta="r1"))
    cache.guardar("p2", Resultado(tipo="consulta", pregunta="p2", respuesta="r2"))
    # Tocar p1 la convierte en más reciente -> p2 debe ser expulsada al guardar p3
    assert cache.obtener("p1") is not None
    cache.guardar("p3", Resultado(tipo="consulta", pregunta="p3", respuesta="r3"))
    assert cache.obtener("p2") is None
    assert cache.obtener("p1") is not None
    assert cache.obtener("p3") is not None

    # Al vencer el TTL debe expirar y borrarse
    reloj["t"] = 111.0
    assert cache.obtener("p1") is None


def test_reintento_corrige_sql_rechazado_y_error_de_postgres(monkeypatch):
    agente.limpiar_cache()
    turnos_responder = []

    class FakeLLM:
        def conversar(self, sistema, mensajes, herramienta, max_tokens=1500):
            if herramienta["toolSpec"]["name"] == "responder":
                turnos_responder.append(list(mensajes))
                n = len(turnos_responder)
                if n == 1:
                    # Intento 1: viola regla de tabla fuera de gold
                    sql = "SELECT * FROM bronze.pedidos"
                elif n == 2:
                    # Intento 2: válido pero simulará fallo de Postgres
                    sql = "SELECT estado FROM gold.dim_cliente"
                else:
                    # Intento 3: válido y Postgres responde bien
                    sql = "SELECT region, COUNT(*) AS n FROM gold.dim_cliente GROUP BY region"
                return RespuestaLLM(
                    contenido=[{"toolUse": {"toolUseId": f"t{n}"}}],
                    tool_use={
                        "toolUseId": f"t{n}",
                        "input": {"tipo": "consulta", "sql": sql, "explicacion": "Clientes por región."},
                    },
                    tokens_in=30,
                    tokens_out=10,
                )
            return RespuestaLLM(
                contenido=[],
                tool_use={
                    "toolUseId": "red1",
                    "input": {"respuesta": "Sudeste tiene 500 clientes y Sur 200.", "grafico": {"tipo": "barras", "x": "region", "y": ["n"]}},
                },
                tokens_in=20,
                tokens_out=10,
            )

    ejecuciones = {"n": 0}

    def fake_select(*args, **kwargs):
        ejecuciones["n"] += 1
        if ejecuciones["n"] == 1:
            raise psycopg.ProgrammingError("column x does not exist")
        return ["region", "n"], [("Sudeste", 500), ("Sur", 200)], False

    monkeypatch.setattr(agente, "ejecutar_select", fake_select)
    res = agente.responder("¿Clientes por región?", [], _cfg(max_reintentos=2), FakeLLM())

    assert res.tipo == "consulta"
    assert res.intentos == 3
    assert len(res.errores_intermedios) == 2
    assert "Tabla no permitida" in res.errores_intermedios[0]
    assert "does not exist" in res.errores_intermedios[1]
    assert res.tokens_in == 110 and res.tokens_out == 40
    assert res.respuesta_validada is True
    agente.limpiar_cache()


def test_agota_reintentos_y_devuelve_error_amigable(monkeypatch):
    agente.limpiar_cache()

    class BadSqlLLM:
        def conversar(self, *args, **kwargs):
            return RespuestaLLM(
                contenido=[],
                tool_use={"toolUseId": "t1", "input": {"tipo": "consulta", "sql": "DELETE FROM gold.dim_fecha"}},
                tokens_in=10,
                tokens_out=5,
            )

    res = agente.responder("Borrá todo", [], _cfg(max_reintentos=1), BadSqlLLM())
    assert res.tipo == "error"
    assert res.intentos == 2
    assert len(res.errores_intermedios) == 2
    assert "No pude armar una consulta válida" in res.respuesta


def test_ramas_aclaracion_fuera_de_alcance_guardrail_y_sin_tool_use():
    agente.limpiar_cache()

    class FixedLLM:
        def __init__(self, respuestas):
            self.respuestas = list(respuestas)
            self.mensajes_recibidos = []

        def conversar(self, sistema, mensajes, herramienta, max_tokens=1500):
            self.mensajes_recibidos.append(list(mensajes))
            return self.respuestas.pop(0)

    # Aclaración (no debe cachearse)
    llm_acl = FixedLLM([
        RespuestaLLM(
            contenido=[],
            tool_use={"toolUseId": "a1", "input": {"tipo": "aclaracion", "explicacion": "Falta métrica", "pregunta_aclaracion": "¿Querés pedidos o facturación?"}},
        )
    ])
    r_acl = agente.responder("¿Cómo fue 2017?", [], _cfg(), llm_acl)
    assert r_acl.tipo == "aclaracion"
    assert r_acl.respuesta == "¿Querés pedidos o facturación?"
    assert agente.obtener_cache("¿Cómo fue 2017?") is None

    # Fuera de alcance (fallback a explicacion cuando motivo falta)
    llm_fda = FixedLLM([
        RespuestaLLM(
            contenido=[],
            tool_use={"toolUseId": "f1", "input": {"tipo": "fuera_de_alcance", "explicacion": "No hay datos de clima."}},
        )
    ])
    r_fda = agente.responder("¿Va a llover?", [], _cfg(), llm_fda)
    assert r_fda.tipo == "fuera_de_alcance"
    assert r_fda.respuesta == "No hay datos de clima."

    # Guardrail intervened
    llm_guard = FixedLLM([RespuestaLLM(contenido=[], tool_use=None, stop_reason="guardrail_intervened")])
    r_guard = agente.responder("Pregunta bloqueada", [], _cfg(), llm_guard)
    assert r_guard.tipo == "fuera_de_alcance"
    assert "políticas de seguridad" in r_guard.respuesta

    # Sin tool_use por max_tokens -> reintenta avisando truncamiento
    llm_trunc = FixedLLM([
        RespuestaLLM(contenido=[{"text": "cortado"}], tool_use=None, stop_reason="max_tokens"),
        RespuestaLLM(contenido=[], tool_use={"toolUseId": "a2", "input": {"tipo": "aclaracion", "pregunta_aclaracion": "¿Qué período?"}}),
    ])
    r_trunc = agente.responder("Decime todo", [], _cfg(max_reintentos=1), llm_trunc)
    assert r_trunc.tipo == "aclaracion"
    assert r_trunc.intentos == 2
    assert "truncó por límite de tokens" in llm_trunc.mensajes_recibidos[1][-1]["content"][0]["text"]


def test_error_llm_en_redaccion_degrada_sin_perder_consulta(monkeypatch):
    agente.limpiar_cache()

    class FailOnRedactLLM:
        def conversar(self, sistema, mensajes, herramienta, max_tokens=1500):
            if herramienta["toolSpec"]["name"] == "responder":
                return RespuestaLLM(
                    contenido=[],
                    tool_use={
                        "toolUseId": "t1",
                        "input": {
                            "tipo": "consulta",
                            "sql": "SELECT COUNT(*) AS pedidos FROM gold.hecho_pedidos",
                            "explicacion": "Total de pedidos registrados.",
                        },
                    },
                    tokens_in=50,
                    tokens_out=15,
                )
            raise ErrorLLM("Throttling en redacción")

    monkeypatch.setattr(agente, "ejecutar_select", lambda *a, **kw: (["pedidos"], [(1234,)], False))
    res = agente.responder("¿Total de pedidos?", [], _cfg(), FailOnRedactLLM())

    assert res.tipo == "consulta"
    assert res.respuesta == "Total de pedidos registrados."
    assert res.respuesta_validada is False
    assert res.filas == [(1234,)]
    assert "Throttling en redacción" in res.errores_intermedios
    agente.limpiar_cache()


def test_captura_error_llm_con_mensaje_amigable():
    agente.limpiar_cache()

    class FailingLLM:
        def conversar(self, *args, **kwargs):
            raise ErrorLLM("El servicio de IA está recibiendo muchas consultas en este momento.")

    res = agente.responder("¿Total de ventas?", [], _cfg(), FailingLLM())
    assert res.tipo == "error"
    assert "muchas consultas" in res.respuesta
    assert len(res.errores_intermedios) == 1


def test_mensajes_historial_filtra_solo_consultas_y_limita_turnos():
    historial = [
        Resultado(tipo="error", pregunta="err", sql="SELECT 1"),
        Resultado(tipo="consulta", pregunta="p1", sql="SELECT 1", respuesta="r1"),
        Resultado(tipo="consulta", pregunta="p2", sql="SELECT 2", respuesta="r2"),
        Resultado(tipo="aclaracion", pregunta="acl", sql=None, respuesta="¿?"),
        Resultado(tipo="consulta", pregunta="p3", sql="SELECT 3", respuesta="r3"),
        Resultado(tipo="consulta", pregunta="p4", sql="SELECT 4", respuesta="r4"),
    ]
    msgs = _mensajes_historial(historial)
    # Solo los últimos 3 (p2, p3, p4), 2 mensajes (user + assistant) por turno = 6
    assert len(msgs) == 6
    preguntas = [m["content"][0]["text"] for m in msgs if m["role"] == "user"]
    assert preguntas == ["p2", "p3", "p4"]


def test_registrar_escribe_jsonl_con_conteo_de_filas_y_tolera_error_io(tmp_path: Path):
    res = Resultado(tipo="consulta", pregunta="¿Ventas?", filas=[("SP", 10), ("RJ", 5)], sql="SELECT 1")
    registrar(res, _cfg(log_dir=str(tmp_path)))

    archivo = tmp_path / "consultas.jsonl"
    lineas = archivo.read_text(encoding="utf-8").splitlines()
    assert len(lineas) == 1
    registro = json.loads(lineas[0])
    assert registro["pregunta"] == "¿Ventas?"
    assert registro["filas"] == 2
    assert "ts" in registro

    # Si log_dir apunta a un archivo regular (no directorio), no debe lanzar excepción
    archivo_bloqueante = tmp_path / "no_es_dir"
    archivo_bloqueante.write_text("x", encoding="utf-8")
    registrar(res, _cfg(log_dir=str(archivo_bloqueante)))
