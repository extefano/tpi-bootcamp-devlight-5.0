"""Tests del control anti-números-inventados de la redacción."""

from nucleo.redaccion import grafico_seguro, numeros_no_respaldados

VALORES = [497971.4, 4496, 486519.0, 23.93, 0.1973, 4.16, 2.84]


def test_acepta_numeros_de_la_tabla_con_formatos():
    texto = "cama_mesa_y_bano vendió R$ 497.971 en 4.496 pedidos; AL tiene 23,93% y el flete pesa 19,73%. Reseña 4,16 vs 2,84."
    assert numeros_no_respaldados(texto, VALORES, set()) == []


def test_detecta_numeros_inventados():
    texto = "La diferencia entre ambas es de R$ 11.452 y creció 35%."
    assert numeros_no_respaldados(texto, VALORES, set()) == ["11.452", "35"]


def test_ignora_numeros_de_la_pregunta_y_pequenos():
    assert numeros_no_respaldados("Las 5 categorías de 2017", VALORES, {2017.0}) == []


def test_grafico_seguro_valida_columnas():
    cols = ["categoria", "ventas"]
    filas = [("a", 10.0), ("b", 5.0)]
    assert grafico_seguro({"tipo": "barras", "x": "categoria", "y": ["ventas"]}, cols, filas)["x"] == "categoria"
    assert grafico_seguro({"tipo": "barras", "x": "inventada", "y": ["nada"]}, cols, filas)["y"] == ["ventas"]
    assert grafico_seguro(None, ["anio_mes", "total"], [("2017-01", 1.0), ("2017-02", 2.0)])["tipo"] == "lineas"
    assert grafico_seguro(None, cols, [("a", 1.0)]) is None
