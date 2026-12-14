"""Tests del control anti-números-inventados, heurística de gráficos y flujo completo de redacción."""

from nucleo.llm import RespuestaLLM
from nucleo.redaccion import (
    _valores_numericos,
    grafico_seguro,
    numeros_no_respaldados,
    redactar,
    resumen_determinista,
)

VALORES = [497971.4, 4496, 486519.0, 23.93, 0.1973, 4.16, 2.84, -15.42]


def test_acepta_numeros_de_la_tabla_con_formatos_y_redondeo():
    texto = (
        "cama_mesa_y_bano vendió R$ 497.971 en 4.496 pedidos; AL tiene 23,93% y el flete pesa 19,73%. "
        "Reseña 4,16 (o 4,2) vs 2,84, con variación de -15,4%."
    )
    assert numeros_no_respaldados(texto, VALORES, set()) == []


def test_detecta_numeros_inventados_y_respeta_limite_de_enteros_pequenos():
    texto = "La diferencia entre ambas es de R$ 11.452, creció 35% y hubo 13 meses."
    assert numeros_no_respaldados(texto, VALORES, set()) == ["11.452", "35", "13"]


def test_ignora_numeros_de_la_pregunta_y_enteros_de_0_a_12():
    assert numeros_no_respaldados("Las 5 categorías de 2017 con 12 meses y 0 errores", VALORES, {2017.0}) == []


def test_valores_numericos_excluye_booleanos_y_extrae_anios_de_texto():
    filas = [
        ("2018-05", True, False, 150, 12.5, None, "sin_anio"),
    ]
    vals = _valores_numericos(filas)
    assert 2018.0 in vals
    assert 150.0 in vals
    assert 12.5 in vals
    assert 1.0 not in vals  # True no debe contarse como 1.0
    assert 0.0 not in vals  # False no debe contarse como 0.0


def test_grafico_seguro_valida_columnas_y_casos_borde():
    cols = ["categoria", "ventas", "pedidos", "flete"]
    filas = [("a", 10.0, 2, 1.5), ("b", 5.0, 1, 0.8)]

    # Válido con 2 métricas (tope de 2 aunque sugiera 3, e ignora eje X repetido en Y)
    g = grafico_seguro({"tipo": "barras", "x": "categoria", "y": ["categoria", "ventas", "pedidos", "flete"]}, cols, filas)
    assert g == {"tipo": "barras", "x": "categoria", "y": ["ventas", "pedidos"]}

    # Columnas inventadas -> cae a heurística
    assert grafico_seguro({"tipo": "barras", "x": "inventada", "y": ["nada"]}, cols, filas) == {
        "tipo": "barras",
        "x": "categoria",
        "y": ["ventas"],
    }

    # Explicitamente "ninguno" -> devuelve None (no fuerza gráfico)
    assert grafico_seguro({"tipo": "ninguno"}, cols, filas) is None

    # Heurística temporal -> lineas
    assert grafico_seguro(None, ["anio_mes", "total"], [("2017-01", 1.0), ("2017-02", 2.0)]) == {
        "tipo": "lineas",
        "x": "anio_mes",
        "y": ["total"],
    }

    # Menos de 2 filas, sin columnas o sin columnas categóricas -> None
    assert grafico_seguro(None, cols, [("a", 1.0, 1, 0.5)]) is None
    assert grafico_seguro(None, [], filas) is None
    assert grafico_seguro(None, ["x", "y"], [(1.0, 2.0), (3.0, 4.0)]) is None


def test_resumen_determinista_cubre_vacio_normal_y_truncado():
    assert "no devolvió filas" in resumen_determinista(["a"], [], False)
    r_normal = resumen_determinista(["a"], [(1,), (2,)], False)
    assert "2 fila(s)" in r_normal and "primeras filas" not in r_normal
    r_trunc = resumen_determinista(["a"], [(1,), (2,)], True)
    assert "2 fila(s)" in r_trunc and "primeras filas" in r_trunc


def test_redactar_sin_filas_no_invoca_llm():
    class FailIfCalledLLM:
        def conversar(self, *args, **kwargs):
            raise AssertionError("No debería llamar al LLM si no hay filas")

    texto, grafico, tin, tout, ok = redactar(FailIfCalledLLM(), "¿Ventas?", [], ["mes", "total"], [], False)
    assert "no devolvió filas" in texto
    assert grafico is None
    assert (tin, tout, ok) == (0, 0, True)


def test_redactar_reintenta_ante_numero_inventado_y_acepta_correccion():
    mensajes_vistos = []

    class FakeLLM:
        def __init__(self):
            self.n = 0

        def conversar(self, sistema, mensajes, herramienta, max_tokens=700):
            self.n += 1
            mensajes_vistos.append(list(mensajes))
            if self.n == 1:
                return RespuestaLLM(
                    contenido=[{"toolUse": {"toolUseId": "r1"}}],
                    tool_use={
                        "toolUseId": "r1",
                        "input": {
                            "respuesta": "SP vendió R$ 999.999 y creció 45%.",
                            "grafico": {"tipo": "barras", "x": "estado", "y": ["ventas"]},
                        },
                    },
                    tokens_in=80,
                    tokens_out=25,
                )
            return RespuestaLLM(
                contenido=[],
                tool_use={
                    "toolUseId": "r2",
                    "input": {
                        "respuesta": "SP registró R$ 150.000 y RJ registró R$ 80.000.",
                        "grafico": {"tipo": "barras", "x": "estado", "y": ["ventas"]},
                    },
                },
                tokens_in=90,
                tokens_out=20,
            )

    texto, grafico, tin, tout, ok = redactar(
        FakeLLM(),
        "¿Ventas por estado en 2017?",
        ["solo ventas válidas"],
        ["estado", "ventas"],
        [("SP", 150000.0), ("RJ", 80000.0)],
        False,
    )
    assert ok is True
    assert "150.000" in texto and "80.000" in texto
    assert grafico == {"tipo": "barras", "x": "estado", "y": ["ventas"]}
    assert (tin, tout) == (170, 45)
    # En el segundo intento debe haberse enviado feedback con los números inventados
    feedback = mensajes_vistos[1][-1]["content"][0]["toolResult"]["content"][0]["text"]
    assert "999.999" in feedback and "45" in feedback


def test_redactar_cae_a_resumen_determinista_si_insiste_con_numeros_inventados_o_sin_tool_use():
    class AlwaysHallucinatingLLM:
        def conversar(self, *args, **kwargs):
            return RespuestaLLM(
                contenido=[],
                tool_use={
                    "toolUseId": "r1",
                    "input": {
                        "respuesta": "El total imaginario fue 777.777.",
                        "grafico": {"tipo": "barras", "x": "estado", "y": ["ventas"]},
                    },
                },
                tokens_in=40,
                tokens_out=10,
            )

    texto, grafico, tin, tout, ok = redactar(
        AlwaysHallucinatingLLM(),
        "¿Ventas?",
        [],
        ["estado", "ventas"],
        [("SP", 100.0), ("RJ", 50.0)],
        True,
    )
    assert ok is False
    assert "2 fila(s)" in texto and "primeras filas" in texto
    assert grafico == {"tipo": "barras", "x": "estado", "y": ["ventas"]}
    assert (tin, tout) == (80, 20)

    class NoToolLLM:
        def conversar(self, *args, **kwargs):
            return RespuestaLLM(contenido=[{"text": "texto libre"}], tool_use=None, tokens_in=15, tokens_out=5)

    texto2, grafico2, tin2, tout2, ok2 = redactar(
        NoToolLLM(), "¿Ventas?", [], ["estado", "ventas"], [("SP", 100.0), ("RJ", 50.0)], False
    )
    assert ok2 is False
    assert "2 fila(s)" in texto2
    assert grafico2 == {"tipo": "barras", "x": "estado", "y": ["ventas"]}
    assert (tin2, tout2) == (15, 5)
