"""Tests del validador: sintaxis, escritura, tablas fuera de gold, funciones peligrosas, reglas de negocio y límites."""

import pytest
import sqlglot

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
    ("sql", "limite_esperado"),
    [
        (OK_CATEGORIAS, "LIMIT 10"),
        ("SELECT dc.region, COUNT(*) AS clientes FROM gold.dim_cliente dc GROUP BY dc.region", "LIMIT 500"),
        ("SELECT dc.region FROM gold.dim_cliente dc;", "LIMIT 500"),
        ("WITH t AS (SELECT dc.estado FROM gold.dim_cliente dc) SELECT estado, COUNT(*) FROM t GROUP BY estado", "LIMIT 500"),
        ("SELECT * FROM gold.vw_ventas_mensuales WHERE es_mes_completo", "LIMIT 500"),
        ("SELECT dc.estado FROM gold.dim_cliente dc WHERE dc.estado LIKE 'S%'", "LIMIT 500"),
    ],
)
def test_consultas_validas_devuelven_postgres_parseable_y_limite_esperado(sql, limite_esperado):
    salida = validar(sql, 500)
    assert limite_esperado in salida
    # Garantiza que el SQL normalizado sigue siendo una única consulta PostgreSQL válida
    parsed = sqlglot.parse(salida, read="postgres")
    assert len(parsed) == 1 and parsed[0] is not None


@pytest.mark.parametrize("sql_vacio", ["", "   ", "\n\t;", ";;;" ])
def test_rechaza_sql_vacio(sql_vacio):
    with pytest.raises(ErrorValidacion, match="vacía"):
        validar(sql_vacio, 500)


def test_rechaza_error_de_sintaxis_y_multiples_sentencias():
    with pytest.raises(ErrorValidacion, match="SQL inválido"):
        validar("SELECT FROM WHERE ???", 500)
    with pytest.raises(ErrorValidacion, match="UNA sentencia"):
        validar("SELECT 1 FROM gold.dim_fecha; SELECT 2 FROM gold.dim_fecha", 500)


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
        "SELECT * FROM gold.dim_fecha FOR SHARE",
        "WITH d AS (DELETE FROM gold.dim_fecha RETURNING *) SELECT * FROM d",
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
        "SELECT * FROM gold.tabla_inexistente",
        "SELECT * FROM pg_catalog.pg_user",
        "SELECT * FROM pg_shadow",
        "SELECT * FROM dim_cliente",
        "SELECT * FROM information_schema.tables",
        "SELECT * FROM generate_series(1, 100000000)",
    ],
)
def test_bloquea_tablas_fuera_de_gold(sql):
    with pytest.raises(ErrorValidacion, match="Tabla no permitida"):
        validar(sql, 500)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT pg_sleep(100)",
        "SELECT lo_import('/etc/passwd')",
        "SELECT dblink('dbname=postgres', 'SELECT 1')",
        "SELECT current_setting('data_directory')",
        "SELECT set_config('statement_timeout', '0', false)",
        "SELECT txid_current()",
        "SELECT query_to_xml('SELECT 1', true, true, '')",
        "SELECT inet_server_addr()",
        "SELECT version()",
        "SELECT dc.estado, pg_sleep(1) FROM gold.dim_cliente dc",
    ],
)
def test_bloquea_funciones_peligrosas(sql):
    with pytest.raises(ErrorValidacion, match="Función no permitida"):
        validar(sql, 500)


def test_regla_venta_valida_y_excepcion_por_estado_pedido():
    sql_sin_filtro = """SELECT dp.categoria, SUM(hi.precio) FROM gold.hecho_items_pedido hi
             JOIN gold.dim_producto dp ON dp.producto_key = hi.producto_key GROUP BY 1"""
    with pytest.raises(ErrorValidacion, match="ventas válidas"):
        validar(sql_sin_filtro, 500)

    sql_por_estado = """SELECT dep.estado_pedido, SUM(hp.valor_productos)
             FROM gold.hecho_pedidos hp
             JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
             GROUP BY dep.estado_pedido"""
    salida = validar(sql_por_estado, 500)
    assert "estado_pedido" in salida


def test_regla_entregado_y_filtro_valido():
    sql = "SELECT AVG(hp.dias_demora) FROM gold.hecho_pedidos hp"
    with pytest.raises(ErrorValidacion, match="entregados"):
        validar(sql, 500)

    sql_ok = """SELECT AVG(hp.dias_demora) FROM gold.hecho_pedidos hp
                JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
                WHERE dep.es_entregado = TRUE"""
    assert "dias_demora" in validar(sql_ok, 500)


def test_regla_avg_ratio_flete_y_formula_correcta():
    sql = """SELECT AVG(hi.ratio_flete) FROM gold.hecho_items_pedido hi
             JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
             WHERE dep.es_venta_valida"""
    with pytest.raises(ErrorValidacion, match="ratio_flete"):
        validar(sql, 500)

    sql_ok = """SELECT SUM(hi.valor_flete) / NULLIF(SUM(hi.precio), 0) AS peso_flete
                FROM gold.hecho_items_pedido hi
                JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
                WHERE dep.es_venta_valida = TRUE"""
    assert "peso_flete" in validar(sql_ok, 500)


def test_regla_no_unir_hechos_directamente_pero_permite_ctes_separadas():
    sql_directo = """SELECT SUM(hp.valor_productos), SUM(hi.precio) FROM gold.hecho_pedidos hp
             JOIN gold.hecho_items_pedido hi ON hi.id_pedido = hp.id_pedido
             JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
             WHERE dep.es_venta_valida"""
    with pytest.raises(ErrorValidacion, match="granularidad"):
        validar(sql_directo, 500)

    sql_ctes = """
        WITH p AS (
            SELECT COUNT(*) AS n_ped
            FROM gold.hecho_pedidos hp
            JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
            WHERE dep.es_venta_valida = TRUE
        ),
        i AS (
            SELECT SUM(hi.precio) AS total_precio
            FROM gold.hecho_items_pedido hi
            JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
            WHERE dep.es_venta_valida = TRUE
        )
        SELECT p.n_ped, i.total_precio FROM p CROSS JOIN i
    """
    salida = validar(sql_ctes, 500)
    assert "LIMIT 500" in salida


def test_limite_se_agrega_se_recorta_y_envuelve_union():
    assert "LIMIT 500" in validar("SELECT dc.estado FROM gold.dim_cliente dc", 500)
    assert "LIMIT 500" in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT 100000", 500)
    assert "LIMIT 500" in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT ALL", 500)
    assert "LIMIT 10" in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT 10", 500)
    assert "LIMIT 500" not in validar("SELECT dc.estado FROM gold.dim_cliente dc LIMIT 10", 500)

    union_sql = (
        "SELECT estado FROM gold.dim_cliente "
        "UNION ALL "
        "SELECT estado FROM gold.dim_vendedor"
    )
    salida_union = validar(union_sql, 25)
    assert "AS resultado" in salida_union
    assert "LIMIT 25" in salida_union
