"""Tests del validador: escritura, tablas fuera de gold, funciones peligrosas y reglas de negocio."""

import pytest

from nucleo.validador import ErrorValidacion, validar

OK_CATEGORIAS = """
SELECT dp.categoria, SUM(hi.valor_total_item) AS facturacion
FROM gold.hecho_items_pedido hi
JOIN gold.dim_producto dp ON dp.producto_key = hi.producto_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dp.categoria ORDER BY facturacion DESC LIMIT 10
"""


@pytest.mark.parametrize(
    "sql",
    [
        OK_CATEGORIAS,
        "SELECT dc.region, COUNT(*) AS clientes FROM gold.dim_cliente dc GROUP BY dc.region",
        "WITH t AS (SELECT dc.estado FROM gold.dim_cliente dc) SELECT estado, COUNT(*) FROM t GROUP BY estado",
        "SELECT * FROM gold.vw_ventas_mensuales WHERE es_mes_completo",
        "SELECT dc.estado FROM gold.dim_cliente dc WHERE dc.estado LIKE 'S%'",
    ],
)
def test_consultas_validas(sql):
    salida = validar(sql, 500)
    assert "LIMIT" in salida.upper()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM gold.hecho_pedidos",
        "UPDATE gold.dim_cliente SET estado = 'SP'",
        "INSERT INTO gold.dim_fecha VALUES (1)",
        "DROP TABLE gold.dim_fecha",
        "TRUNCATE gold.dim_fecha",
        "SELECT 1; DELETE FROM gold.dim_fecha",
        "SELECT * INTO gold.copia FROM gold.dim_fecha",
        "SELECT * FROM gold.dim_fecha FOR UPDATE",
        "COPY gold.dim_fecha TO '/tmp/x'",
        "SET statement_timeout = 0",
        "GRANT SELECT ON gold.dim_fecha TO public",
    ],
)
def test_bloquea_escritura_y_administracion(sql):
    with pytest.raises(ErrorValidacion):
        validar(sql, 500)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM bronze.pedidos",
        "SELECT * FROM silver.pedidos_limpios",
        "SELECT * FROM pg_catalog.pg_user",
        "SELECT * FROM pg_shadow",
        "SELECT * FROM dim_cliente",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM generate_series(1, 100000000)",
    ],
)
def test_bloquea_tablas_fuera_de_gold(sql):
    with pytest.raises(ErrorValidacion):
        validar(sql, 500)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT pg_sleep(100)",
        "SELECT current_setting('data_directory')",
        "SELECT version()",
        "SELECT dc.estado, pg_sleep(1) FROM gold.dim_cliente dc",
    ],
)
def test_bloquea_funciones_peligrosas(sql):
    with pytest.raises(ErrorValidacion):
        validar(sql, 500)


def test_regla_venta_valida():
    sql = """SELECT dp.categoria, SUM(hi.precio) FROM gold.hecho_items_pedido hi
             JOIN gold.dim_producto dp ON dp.producto_key = hi.producto_key GROUP BY 1"""
    with pytest.raises(ErrorValidacion, match="ventas válidas"):
        validar(sql, 500)


def test_regla_entregado():
    sql = "SELECT AVG(hp.dias_demora) FROM gold.hecho_pedidos hp"
    with pytest.raises(ErrorValidacion, match="entregados"):
        validar(sql, 500)


def test_regla_avg_ratio_flete():
    sql = """SELECT AVG(hi.ratio_flete) FROM gold.hecho_items_pedido hi
             JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
             WHERE dep.es_venta_valida"""
    with pytest.raises(ErrorValidacion, match="ratio_flete"):
        validar(sql, 500)


def test_regla_no_unir_hechos():
    sql = """SELECT SUM(hp.valor_productos), SUM(hi.precio) FROM gold.hecho_pedidos hp
             JOIN gold.hecho_items_pedido hi ON hi.id_pedido = hp.id_pedido
             JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
             WHERE dep.es_venta_valida"""
    with pytest.raises(ErrorValidacion, match="granularidad"):
        validar(sql, 500)


def test_limite_se_agrega_y_se_recorta():
    assert "LIMIT 500" in validar("SELECT dc.estado FROM gold.dim_cliente dc", 500)
    assert "LIMIT 500" in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT 100000", 500)
    assert "LIMIT 10" in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT 10", 500)
