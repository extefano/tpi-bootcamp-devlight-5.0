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
