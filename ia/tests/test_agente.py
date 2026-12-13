"""Tests del control semántico sobre el resultado (categorías repetidas en consultas agregadas)."""

from nucleo.agente import categorias_repetidas

SQL_AGRUPADO = "SELECT anio_mes, SUM(x) FROM t GROUP BY fecha_key, anio_mes"


def test_detecta_meses_repetidos():
    filas = [("2017-01", 10.0), ("2017-01", 20.0), ("2017-02", 5.0)]
    msg = categorias_repetidas(SQL_AGRUPADO, ["anio_mes", "facturacion"], filas)
    assert msg and "anio_mes='2017-01'" in msg


def test_acepta_resultado_sin_repetidos():
    filas = [("2017-01", 10.0), ("2017-02", 5.0)]
    assert categorias_repetidas(SQL_AGRUPADO, ["anio_mes", "facturacion"], filas) is None


def test_no_aplica_sin_group_by_ni_con_solo_numeros():
    filas = [("a", 1.0), ("a", 2.0)]
    assert categorias_repetidas("SELECT a, b FROM t", ["a", "b"], filas) is None
    assert categorias_repetidas(SQL_AGRUPADO, ["x", "y"], [(1.0, 2.0), (1.0, 2.0)]) is None


def test_booleanos_cuentan_como_categoria():
    filas = [(True, 1.0), (False, 2.0), (None, 3.0)]
    assert categorias_repetidas(SQL_AGRUPADO, ["es_tardia", "n"], filas) is None


def test_cache_reutiliza_pregunta_independiente_y_evita_llamar_llm(monkeypatch):
    from nucleo import agente
    from nucleo.config import Config
    from nucleo.llm import RespuestaLLM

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
    cfg = Config("dsn", "dsn_mb", "model", "us-east-2", 500, 15, 1, 6, 400, "/tmp")
    llm = FakeLLM()

    r1 = agente.responder("¿Cuántos pedidos hay?", [], cfg, llm)
    assert r1.tipo == "consulta"
    assert r1.desde_cache is False
    assert r1.pregunta == "¿Cuántos pedidos hay?"
    assert llamadas["n"] == 2

    r2 = agente.responder("  ¿cuántos   pedidos hay? ", [], cfg, llm)
    assert r2.tipo == "consulta"
    assert r2.desde_cache is True
    assert r2.tokens_in == 0 and r2.tokens_out == 0
    assert llamadas["n"] == 2

    # Con historial previo no usa caché
    r3 = agente.responder("¿Cuántos pedidos hay?", [r1], cfg, llm)
    assert r3.desde_cache is False
    assert llamadas["n"] == 4
    agente.limpiar_cache()


def test_captura_error_llm_con_mensaje_amigable():
    from nucleo import agente
    from nucleo.config import Config
    from nucleo.llm import ErrorLLM

    agente.limpiar_cache()

    class FailingLLM:
        def conversar(self, *args, **kwargs):
            raise ErrorLLM("El servicio de IA está recibiendo muchas consultas en este momento.")

    cfg = Config("dsn", "dsn_mb", "model", "us-east-2", 500, 15, 1, 6, 400, "/tmp")
    res = agente.responder("¿Total de ventas?", [], cfg, FailingLLM())
    assert res.tipo == "error"
    assert "muchas consultas" in res.respuesta
