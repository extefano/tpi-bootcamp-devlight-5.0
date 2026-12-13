"""Paso 3 (Transform Script): Modelo OLAP Definitivo Silver -> Gold en Python.

Implementa exactamente el esquema de `modelo_olap_olist_limpio.html`:
  - 8 tablas · 9 relaciones 1:N (en el schema `gold` del DW Medallion):
      Dimensiones compartidas (3): dim_fecha, dim_estado_pedido, dim_cliente
      Dimensiones específicas (3): dim_metodo_pago (con fila 0 = Sin pago), dim_vendedor, dim_producto
      Tablas de hechos (2)       : hecho_pedidos (grano pedido), hecho_items_pedido (grano ítem)
  - es_mes_completo   : ene 2017 – jul 2018
  - elegible_recompra : primera_compra_fecha <= mar 2018
  - Filtro oficial GMV: dim_estado_pedido.es_venta_valida
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import psycopg

from scripts.etl.common import (
    build_dw_dsn,
    copy_df_to_table,
    load_project_envs,
    parse_pg_bool,
    publish_layer_snapshot,
    read_table_df,
)

GOLD_DDL = """
DROP SCHEMA IF EXISTS gold CASCADE;
CREATE SCHEMA gold;

-- 1. Dimensiones específicas y compartidas
CREATE TABLE gold.dim_metodo_pago (
    metodo_pago_key INTEGER PRIMARY KEY,
    metodo_pago     TEXT    NOT NULL,
    rango_cuotas    TEXT    NOT NULL,
    UNIQUE (metodo_pago, rango_cuotas)
);

CREATE TABLE gold.dim_estado_pedido (
    estado_pedido_key INTEGER PRIMARY KEY,
    estado_pedido     TEXT    NOT NULL UNIQUE,
    es_entregado      BOOLEAN NOT NULL,
    es_venta_valida   BOOLEAN NOT NULL
);

CREATE TABLE gold.dim_fecha (
    fecha_key       INTEGER  PRIMARY KEY,
    fecha           DATE     NOT NULL UNIQUE,
    anio            SMALLINT NOT NULL,
    trimestre       SMALLINT NOT NULL,
    mes             SMALLINT NOT NULL,
    anio_mes        CHAR(7)  NOT NULL,
    es_mes_completo BOOLEAN  NOT NULL
);

CREATE TABLE gold.dim_cliente (
    cliente_key                INTEGER PRIMARY KEY,
    id_cliente_unico           TEXT    NOT NULL UNIQUE,
    estado                     VARCHAR(2),
    region                     TEXT    NOT NULL,
    primera_compra_fecha       DATE,
    elegible_recompra          BOOLEAN NOT NULL,
    es_cliente_recurrente      BOOLEAN NOT NULL,
    primera_compra_fue_tardia  BOOLEAN,
    puntaje_primera_review     NUMERIC(4, 2),
    uso_voucher_primera_compra BOOLEAN NOT NULL,
    categoria_primera_compra   TEXT    NOT NULL
);

CREATE TABLE gold.dim_vendedor (
    vendedor_key INTEGER PRIMARY KEY,
    id_vendedor  TEXT    NOT NULL UNIQUE,
    estado       VARCHAR(2),
    region       TEXT    NOT NULL
);

CREATE TABLE gold.dim_producto (
    producto_key INTEGER PRIMARY KEY,
    id_producto  TEXT    NOT NULL UNIQUE,
    categoria    TEXT    NOT NULL,
    peso_g       INTEGER
);

-- 2. Tablas de hechos (constelación de 2 granos, 9 relaciones 1:N)
CREATE TABLE gold.hecho_pedidos (
    id_pedido               TEXT           PRIMARY KEY,
    cliente_key             INTEGER        NOT NULL REFERENCES gold.dim_cliente (cliente_key),
    estado_pedido_key       INTEGER        NOT NULL REFERENCES gold.dim_estado_pedido (estado_pedido_key),
    metodo_pago_key         INTEGER        NOT NULL REFERENCES gold.dim_metodo_pago (metodo_pago_key),
    fecha_compra_key        INTEGER        NOT NULL REFERENCES gold.dim_fecha (fecha_key),
    valor_productos         NUMERIC(12, 2) NOT NULL,
    total_flete             NUMERIC(12, 2) NOT NULL,
    max_cuotas              SMALLINT       NOT NULL,
    uso_voucher             BOOLEAN        NOT NULL,
    puntaje_resena_promedio NUMERIC(4, 2),
    es_resena_negativa      BOOLEAN,
    dias_aprobacion         NUMERIC(10, 2),
    dias_despacho_vendedor  NUMERIC(10, 2),
    dias_transito_correo    NUMERIC(10, 2),
    dias_entrega_total      NUMERIC(10, 2),
    dias_demora             NUMERIC(10, 2),
    es_entrega_tardia       BOOLEAN,
    es_multivendedor        BOOLEAN        NOT NULL,
    es_primer_pedido        BOOLEAN        NOT NULL
);

CREATE TABLE gold.hecho_items_pedido (
    id_pedido           TEXT           NOT NULL,
    id_item_pedido      INTEGER        NOT NULL,
    cliente_key         INTEGER        NOT NULL REFERENCES gold.dim_cliente (cliente_key),
    estado_pedido_key   INTEGER        NOT NULL REFERENCES gold.dim_estado_pedido (estado_pedido_key),
    fecha_compra_key    INTEGER        NOT NULL REFERENCES gold.dim_fecha (fecha_key),
    producto_key        INTEGER        NOT NULL REFERENCES gold.dim_producto (producto_key),
    vendedor_key        INTEGER        NOT NULL REFERENCES gold.dim_vendedor (vendedor_key),
    precio              NUMERIC(12, 2) NOT NULL,
    valor_flete         NUMERIC(12, 2) NOT NULL,
    valor_total_item    NUMERIC(12, 2) NOT NULL,
    ratio_flete         NUMERIC(10, 4),
    despacho_en_termino BOOLEAN,
    PRIMARY KEY (id_pedido, id_item_pedido)
);
"""

GOLD_POST_LOAD_SQL = """
-- Índices sobre Dimensiones y las 9 FKs
CREATE INDEX ix_gold_dim_fecha_anio_mes     ON gold.dim_fecha (anio_mes);
CREATE INDEX ix_gold_dim_cliente_estado     ON gold.dim_cliente (estado);
CREATE INDEX ix_gold_dim_cliente_region     ON gold.dim_cliente (region);
CREATE INDEX ix_gold_dim_cliente_recurrente ON gold.dim_cliente (es_cliente_recurrente);
CREATE INDEX ix_gold_dim_vendedor_estado    ON gold.dim_vendedor (estado);
CREATE INDEX ix_gold_dim_producto_categoria ON gold.dim_producto (categoria);

CREATE INDEX ix_gold_hp_cliente             ON gold.hecho_pedidos (cliente_key);
CREATE INDEX ix_gold_hp_estado              ON gold.hecho_pedidos (estado_pedido_key);
CREATE INDEX ix_gold_hp_metodo_pago         ON gold.hecho_pedidos (metodo_pago_key);
CREATE INDEX ix_gold_hp_fecha_compra        ON gold.hecho_pedidos (fecha_compra_key);

CREATE INDEX ix_gold_hip_cliente            ON gold.hecho_items_pedido (cliente_key);
CREATE INDEX ix_gold_hip_estado             ON gold.hecho_items_pedido (estado_pedido_key);
CREATE INDEX ix_gold_hip_fecha_compra       ON gold.hecho_items_pedido (fecha_compra_key);
CREATE INDEX ix_gold_hip_producto           ON gold.hecho_items_pedido (producto_key);
CREATE INDEX ix_gold_hip_vendedor           ON gold.hecho_items_pedido (vendedor_key);

-- Vistas semánticas BI (usando el filtro oficial GMV: es_venta_valida = TRUE)
CREATE OR REPLACE VIEW gold.vw_ventas_mensuales AS
SELECT
    df.anio,
    df.mes,
    df.anio_mes,
    df.es_mes_completo,
    COUNT(*)                                                                  AS total_pedidos,
    COUNT(DISTINCT hp.cliente_key)                                            AS clientes_unicos,
    SUM(CASE WHEN hp.es_primer_pedido THEN 1 ELSE 0 END)                      AS pedidos_primer_compra,
    SUM(hp.valor_productos)                                                   AS valor_productos,
    SUM(hp.total_flete)                                                       AS total_flete,
    SUM(hp.valor_productos + hp.total_flete)                                  AS gmv_total,
    ROUND(SUM(hp.valor_productos + hp.total_flete) / NULLIF(COUNT(*), 0), 2)  AS ticket_promedio,
    ROUND(SUM(hp.total_flete) / NULLIF(SUM(hp.valor_productos), 0), 4)        AS ratio_flete_global,
    ROUND(AVG(hp.puntaje_resena_promedio), 2)                                 AS puntaje_resena_promedio,
    ROUND(
        100.0 * SUM(CASE WHEN hp.es_entrega_tardia = FALSE THEN 1 ELSE 0 END)
        / NULLIF(COUNT(hp.es_entrega_tardia), 0),
        2
    ) AS pct_entregas_a_tiempo
FROM gold.hecho_pedidos hp
JOIN gold.dim_fecha df          ON df.fecha_key = hp.fecha_compra_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY df.anio, df.mes, df.anio_mes, df.es_mes_completo
ORDER BY df.anio_mes;

CREATE OR REPLACE VIEW gold.vw_ventas_por_categoria AS
SELECT
    dp.categoria,
    COUNT(*)                                                    AS cantidad_items,
    COUNT(DISTINCT hip.id_pedido)                               AS cantidad_pedidos,
    SUM(hip.precio)                                             AS total_precio,
    SUM(hip.valor_flete)                                        AS total_flete,
    SUM(hip.valor_total_item)                                   AS gmv_total,
    ROUND(SUM(hip.valor_flete) / NULLIF(SUM(hip.precio), 0), 4) AS ratio_flete_global,
    ROUND(
        100.0 * SUM(CASE WHEN hip.despacho_en_termino THEN 1 ELSE 0 END)
        / NULLIF(COUNT(hip.despacho_en_termino), 0),
        2
    ) AS pct_despacho_en_termino
FROM gold.hecho_items_pedido hip
JOIN gold.dim_producto dp       ON dp.producto_key = hip.producto_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hip.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dp.categoria
ORDER BY gmv_total DESC;

CREATE OR REPLACE VIEW gold.vw_desempeno_logistico AS
SELECT
    dc.region,
    dc.estado                                 AS estado_cliente,
    hp.es_entrega_tardia,
    COUNT(*)                                  AS cantidad_pedidos,
    ROUND(AVG(hp.dias_aprobacion), 2)         AS dias_aprobacion_prom,
    ROUND(AVG(hp.dias_despacho_vendedor), 2)  AS dias_despacho_prom,
    ROUND(AVG(hp.dias_transito_correo), 2)    AS dias_transito_prom,
    ROUND(AVG(hp.dias_entrega_total), 2)      AS dias_entrega_total_prom,
    ROUND(AVG(hp.dias_demora), 2)             AS dias_demora_prom,
    ROUND(AVG(hp.puntaje_resena_promedio), 2) AS puntaje_resena_promedio,
    ROUND(
        100.0 * SUM(CASE WHEN hp.es_resena_negativa THEN 1 ELSE 0 END)
        / NULLIF(COUNT(hp.es_resena_negativa), 0),
        2
    ) AS pct_resena_negativa
FROM gold.hecho_pedidos hp
JOIN gold.dim_cliente dc        ON dc.cliente_key = hp.cliente_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_entregado = TRUE
  AND hp.es_entrega_tardia IS NOT NULL
GROUP BY dc.region, dc.estado, hp.es_entrega_tardia;

CREATE OR REPLACE VIEW gold.vw_metodos_pago_resumen AS
SELECT
    dmp.metodo_pago,
    dmp.rango_cuotas,
    COUNT(*)                                 AS total_pedidos,
    SUM(hp.valor_productos + hp.total_flete) AS gmv_total,
    ROUND(AVG(hp.max_cuotas), 2)             AS max_cuotas_promedio,
    SUM(CASE WHEN hp.uso_voucher THEN 1 ELSE 0 END) AS pedidos_con_voucher
FROM gold.hecho_pedidos hp
JOIN gold.dim_metodo_pago dmp   ON dmp.metodo_pago_key = hp.metodo_pago_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dmp.metodo_pago, dmp.rango_cuotas
ORDER BY gmv_total DESC;

-- Rol de solo lectura sobre Gold
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gold_ro') THEN
        CREATE ROLE gold_ro NOLOGIN;
    END IF;
END
$$;

REVOKE ALL ON SCHEMA bronze, silver FROM gold_ro;
GRANT USAGE ON SCHEMA gold TO gold_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO gold_ro;
"""


def _build_dim_fecha() -> pd.DataFrame:
    dates = pd.date_range("2016-01-01", "2020-12-31", freq="D")
    return pd.DataFrame(
        {
            "fecha_key": dates.strftime("%Y%m%d").astype("int64"),
            "fecha": dates.strftime("%Y-%m-%d"),
            "anio": dates.year.astype("int64"),
            "trimestre": dates.quarter.astype("int64"),
            "mes": dates.month.astype("int64"),
            "anio_mes": dates.strftime("%Y-%m"),
            "es_mes_completo": (
                (dates >= pd.Timestamp("2017-01-01"))
                & (dates <= pd.Timestamp("2018-07-31"))
            ),
        }
    )


def _to_fecha_key(series: pd.Series) -> pd.Series:
    dt = pd.to_datetime(series, utc=True, format="mixed", errors="coerce")
    return dt.dt.strftime("%Y%m%d").astype("int64")


def _reconcile_in_python(
    conn: psycopg.Connection,
    dim_cliente: pd.DataFrame,
    dim_producto: pd.DataFrame,
    dim_vendedor: pd.DataFrame,
    hecho_pedidos: pd.DataFrame,
    hecho_items: pd.DataFrame,
) -> list[tuple[str, int, float | None]]:
    """Valida en Python que conteos y montos Bronze <-> Gold cuadren al centavo."""
    with conn.cursor() as cur:
        br_pedidos = int(cur.execute("SELECT COUNT(*) FROM bronze.pedidos;").fetchone()[0])
        br_items = int(cur.execute("SELECT COUNT(*) FROM bronze.items_pedido;").fetchone()[0])
        br_clientes = int(
            cur.execute("SELECT COUNT(DISTINCT id_cliente_unico) FROM bronze.clientes;").fetchone()[0]
        )
        br_prod = int(cur.execute("SELECT COUNT(*) FROM bronze.productos;").fetchone()[0])
        br_vend = int(cur.execute("SELECT COUNT(*) FROM bronze.vendedores;").fetchone()[0])
        br_precio, br_flete = cur.execute(
            "SELECT ROUND(SUM(precio)::NUMERIC, 2), ROUND(SUM(valor_flete)::NUMERIC, 2) FROM bronze.items_pedido;"
        ).fetchone()

    checks = [
        ("pedidos", br_pedidos, len(hecho_pedidos)),
        ("items_pedido", br_items, len(hecho_items)),
        ("clientes_unicos", br_clientes, len(dim_cliente)),
        ("productos", br_prod, len(dim_producto)),
        ("vendedores", br_vend, len(dim_vendedor)),
    ]
    for label, expected, actual in checks:
        if expected != actual:
            raise RuntimeError(f"Cuadratura fallida {label}: bronze={expected}, gold={actual}")

    go_precio = round(float(hecho_items["precio"].sum()), 2)
    hp_precio = round(float(hecho_pedidos["valor_productos"].sum()), 2)
    go_flete = round(float(hecho_items["valor_flete"].sum()), 2)
    hp_flete = round(float(hecho_pedidos["total_flete"].sum()), 2)

    if abs(float(br_precio) - go_precio) > 0.01 or abs(float(br_precio) - hp_precio) > 0.01:
        raise RuntimeError(
            f"Cuadratura fallida precio: br={br_precio}, items={go_precio}, pedidos={hp_precio}"
        )
    if abs(float(br_flete) - go_flete) > 0.01 or abs(float(br_flete) - hp_flete) > 0.01:
        raise RuntimeError(
            f"Cuadratura fallida flete: br={br_flete}, items={go_flete}, pedidos={hp_flete}"
        )

    gmv_pedidos = round(float((hecho_pedidos["valor_productos"] + hecho_pedidos["total_flete"]).sum()), 2)
    gmv_items = round(float(hecho_items["valor_total_item"].sum()), 2)

    return [
        ("dim_vendedor", len(dim_vendedor), None),
        ("dim_producto", len(dim_producto), None),
        ("dim_cliente", len(dim_cliente), None),
        ("hecho_items_pedido", len(hecho_items), gmv_items),
        ("hecho_pedidos", len(hecho_pedidos), gmv_pedidos),
    ]


def run_step3(
    dsn: str,
    *,
    local_lake_dir: Path | None = None,
    s3_bucket: str | None = None,
    snapshot_date: str | None = None,
) -> list[tuple[str, int, float | None]]:
    """Ejecuta Silver -> Gold (modelo definitivo 8 tablas) en Python, exporta snapshot y cuadra datos."""
    with psycopg.connect(dsn, autocommit=False) as conn:
        clientes_s = read_table_df(conn, "silver", "clientes_consolidados")
        vendedores_s = read_table_df(conn, "silver", "vendedores_limpios")
        productos_s = read_table_df(conn, "silver", "productos_limpios")
        pedidos_s = read_table_df(conn, "silver", "pedidos_limpios")
        items_s = read_table_df(conn, "silver", "items_pedido_limpios")

        # 1. Dimensiones (6)
        dim_fecha = _build_dim_fecha()

        estados = sorted(pedidos_s["estado_pedido"].dropna().unique().tolist())
        dim_estado_pedido = pd.DataFrame(
            {
                "estado_pedido_key": range(1, len(estados) + 1),
                "estado_pedido": estados,
                "es_entregado": [e == "entregado" for e in estados],
                "es_venta_valida": [e not in {"cancelado", "no_disponible"} for e in estados],
            }
        )

        # dim_metodo_pago incluye fila 0 = Sin pago
        pares_pago = sorted(
            {
                (str(m), str(r))
                for m, r in zip(pedidos_s["metodo_pago"], pedidos_s["rango_cuotas"])
                if not (str(m) == "Sin pago" and str(r) == "Sin pago")
            }
        )
        dim_metodo_pago = pd.DataFrame(
            [{"metodo_pago_key": 0, "metodo_pago": "Sin pago", "rango_cuotas": "Sin pago"}]
            + [
                {"metodo_pago_key": idx, "metodo_pago": m, "rango_cuotas": r}
                for idx, (m, r) in enumerate(pares_pago, start=1)
            ]
        )

        dim_cliente = clientes_s.sort_values("id_cliente_unico").reset_index(drop=True)
        dim_cliente.insert(0, "cliente_key", range(1, len(dim_cliente) + 1))
        for bcol in ("elegible_recompra", "es_cliente_recurrente", "primera_compra_fue_tardia", "uso_voucher_primera_compra"):
            dim_cliente[bcol] = parse_pg_bool(dim_cliente[bcol])

        dim_vendedor = vendedores_s[["id_vendedor", "estado", "region"]].sort_values("id_vendedor").reset_index(drop=True)
        dim_vendedor.insert(0, "vendedor_key", range(1, len(dim_vendedor) + 1))

        dim_producto = productos_s[["id_producto", "categoria", "peso_g"]].sort_values("id_producto").reset_index(drop=True)
        dim_producto.insert(0, "producto_key", range(1, len(dim_producto) + 1))
        dim_producto["peso_g"] = pd.to_numeric(dim_producto["peso_g"], errors="coerce").astype("Int64")

        # Mapas rápidos
        map_cliente = dict(zip(dim_cliente["id_cliente_unico"], dim_cliente["cliente_key"]))
        map_vendedor = dict(zip(dim_vendedor["id_vendedor"], dim_vendedor["vendedor_key"]))
        map_producto = dict(zip(dim_producto["id_producto"], dim_producto["producto_key"]))
        map_estado = dict(zip(dim_estado_pedido["estado_pedido"], dim_estado_pedido["estado_pedido_key"]))
        map_pago = {
            (m, r): k
            for k, m, r in zip(
                dim_metodo_pago["metodo_pago_key"],
                dim_metodo_pago["metodo_pago"],
                dim_metodo_pago["rango_cuotas"],
            )
        }

        # 2. Tablas de hechos (2)
        metodo_pago_keys = [
            map_pago[(str(m), str(r))]
            for m, r in zip(pedidos_s["metodo_pago"], pedidos_s["rango_cuotas"])
        ]

        hecho_pedidos = pd.DataFrame(
            {
                "id_pedido": pedidos_s["id_pedido"],
                "cliente_key": pedidos_s["id_cliente_unico"].map(map_cliente).astype("int64"),
                "estado_pedido_key": pedidos_s["estado_pedido"].map(map_estado).astype("int64"),
                "metodo_pago_key": pd.Series(metodo_pago_keys, dtype="int64"),
                "fecha_compra_key": _to_fecha_key(pedidos_s["fecha_compra"]),
                "valor_productos": pedidos_s["valor_productos"].round(2),
                "total_flete": pedidos_s["total_flete"].round(2),
                "max_cuotas": pedidos_s["max_cuotas"].astype("int64"),
                "uso_voucher": parse_pg_bool(pedidos_s["uso_voucher"]),
                "puntaje_resena_promedio": pedidos_s["puntaje_resena_promedio"],
                "es_resena_negativa": parse_pg_bool(pedidos_s["es_resena_negativa"]),
                "dias_aprobacion": pedidos_s["dias_aprobacion"],
                "dias_despacho_vendedor": pedidos_s["dias_despacho_vendedor"],
                "dias_transito_correo": pedidos_s["dias_transito_correo"],
                "dias_entrega_total": pedidos_s["dias_entrega_total"],
                "dias_demora": pedidos_s["dias_demora"],
                "es_entrega_tardia": parse_pg_bool(pedidos_s["es_entrega_tardia"]),
                "es_multivendedor": parse_pg_bool(pedidos_s["es_multivendedor"]),
                "es_primer_pedido": parse_pg_bool(pedidos_s["es_primer_pedido"]),
            }
        )

        hecho_items = pd.DataFrame(
            {
                "id_pedido": items_s["id_pedido"],
                "id_item_pedido": items_s["id_item_pedido"].astype("int64"),
                "cliente_key": items_s["id_cliente_unico"].map(map_cliente).astype("int64"),
                "estado_pedido_key": items_s["estado_pedido"].map(map_estado).astype("int64"),
                "fecha_compra_key": _to_fecha_key(items_s["fecha_compra"]),
                "producto_key": items_s["id_producto"].map(map_producto).astype("int64"),
                "vendedor_key": items_s["id_vendedor"].map(map_vendedor).astype("int64"),
                "precio": items_s["precio"].round(2),
                "valor_flete": items_s["valor_flete"].round(2),
                "valor_total_item": items_s["valor_total_item"].round(2),
                "ratio_flete": items_s["ratio_flete"],
                "despacho_en_termino": parse_pg_bool(items_s["despacho_en_termino"]),
            }
        )

        # 3. Carga en `gold.*` + índices + vistas + permisos
        with conn.cursor() as cur:
            cur.execute(GOLD_DDL)

        load_order: list[tuple[str, pd.DataFrame]] = [
            ("dim_metodo_pago", dim_metodo_pago),
            ("dim_estado_pedido", dim_estado_pedido),
            ("dim_fecha", dim_fecha),
            ("dim_cliente", dim_cliente),
            ("dim_vendedor", dim_vendedor),
            ("dim_producto", dim_producto),
            ("hecho_pedidos", hecho_pedidos),
            ("hecho_items_pedido", hecho_items),
        ]
        for name, df in load_order:
            n = copy_df_to_table(conn, df, "gold", name)
            print(f"  [OK] gold.{name}: {n:,} filas")

        with conn.cursor() as cur:
            cur.execute(GOLD_POST_LOAD_SQL)
        conn.commit()

        summary = _reconcile_in_python(
            conn, dim_cliente, dim_producto, dim_vendedor, hecho_pedidos, hecho_items
        )
        conn.commit()
        with conn.cursor() as cur:
            for name, _ in load_order:
                cur.execute(f"ANALYZE gold.{name};")
        conn.commit()

        manifest = publish_layer_snapshot(
            load_order,
            layer="gold",
            local_lake_dir=local_lake_dir,
            s3_bucket=s3_bucket,
            snapshot_date=snapshot_date,
        )
        if manifest is not None:
            dest = f"s3://{s3_bucket}/gold/{manifest['snapshot_date']}" if s3_bucket else str(local_lake_dir / "gold" / manifest["snapshot_date"])
            print(f"  [OK] Snapshot gold exportado -> {dest} ({manifest['total_bytes_gz'] / 1024 / 1024:.2f} MB)")

    return summary


def main() -> int:
    load_project_envs()
    parser = argparse.ArgumentParser(description="Paso 3: Transformación Silver -> Gold en Python.")
    parser.add_argument("--dsn", default=None)
    parser.add_argument("--lake-dir", type=Path, default=None)
    parser.add_argument("--s3-bucket", default=os.environ.get("S3_BUCKET"))
    parser.add_argument("--snapshot-date", default=None)
    args = parser.parse_args()
    s3_bucket = None if args.lake_dir is not None else (args.s3_bucket or None)
    summary = run_step3(
        build_dw_dsn(args.dsn),
        local_lake_dir=args.lake_dir,
        s3_bucket=s3_bucket,
        snapshot_date=args.snapshot_date,
    )
    print("  [OK] Cuadratura Bronze <-> Gold verificada:")
    for tabla, filas, monto in summary:
        monto_txt = f" | monto_ref={monto:,.2f}" if monto is not None else ""
        print(f"    - {tabla}: {filas:,} filas{monto_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
