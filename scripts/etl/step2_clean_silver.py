"""Paso 2 (Cleaning Script): Limpieza y conformación Bronze -> Silver en Python.

Alineado con el modelo OLAP definitivo (modelo_olap_olist_limpio.html):
  - Región de Brasil (IBGE) derivada de `estado` (UF) para clientes y vendedores
  - Métricas de tiempos de pedido desglosadas (aprobación, despacho, tránsito, total, demora)
  - Cumplimiento de despacho por ítem (`despacho_en_termino`) y `ratio_flete`
  - Atributos de primera compra y cohorte de recompra (`elegible_recompra` <= 2018-03-31)
"""

from __future__ import annotations

import argparse
import gc
import os
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import numpy as np
import pandas as pd
import psycopg

from scripts.etl.common import (
    build_dw_dsn,
    copy_df_to_table,
    load_project_envs,
    publish_layer_snapshot,
    read_table_df,
)

UF_TO_REGION: dict[str, str] = {
    "AC": "Norte",
    "AP": "Norte",
    "AM": "Norte",
    "PA": "Norte",
    "RO": "Norte",
    "RR": "Norte",
    "TO": "Norte",
    "AL": "Nordeste",
    "BA": "Nordeste",
    "CE": "Nordeste",
    "MA": "Nordeste",
    "PB": "Nordeste",
    "PE": "Nordeste",
    "PI": "Nordeste",
    "RN": "Nordeste",
    "SE": "Nordeste",
    "DF": "Centro-Oeste",
    "GO": "Centro-Oeste",
    "MT": "Centro-Oeste",
    "MS": "Centro-Oeste",
    "ES": "Sudeste",
    "MG": "Sudeste",
    "RJ": "Sudeste",
    "SP": "Sudeste",
    "PR": "Sul",
    "RS": "Sul",
    "SC": "Sul",
}

SILVER_DDL = """
DROP SCHEMA IF EXISTS silver CASCADE;
CREATE SCHEMA silver;

CREATE TABLE silver.geolocalizacion_limpia (
    prefijo_codigo_postal VARCHAR(5) PRIMARY KEY,
    latitud               DOUBLE PRECISION,
    longitud              DOUBLE PRECISION,
    ciudad                TEXT,
    estado                VARCHAR(2),
    region                TEXT NOT NULL,
    puntos_origen         INTEGER NOT NULL
);

CREATE TABLE silver.vendedores_limpios (
    id_vendedor           TEXT PRIMARY KEY,
    prefijo_codigo_postal VARCHAR(5),
    ciudad                TEXT,
    estado                VARCHAR(2),
    region                TEXT NOT NULL
);

CREATE TABLE silver.productos_limpios (
    id_producto TEXT PRIMARY KEY,
    categoria   TEXT NOT NULL,
    peso_g      INTEGER
);

CREATE TABLE silver.resenas_por_pedido (
    id_pedido               TEXT PRIMARY KEY,
    cantidad_resenas        INTEGER NOT NULL,
    puntaje_resena_promedio NUMERIC(4, 2),
    puntaje_resena_minimo   SMALLINT,
    es_resena_negativa      BOOLEAN
);

CREATE TABLE silver.pedidos_limpios (
    id_pedido               TEXT PRIMARY KEY,
    id_cliente_unico        TEXT NOT NULL,
    estado_pedido           TEXT NOT NULL,
    fecha_compra            TIMESTAMP,
    metodo_pago             TEXT NOT NULL,
    rango_cuotas            TEXT NOT NULL,
    valor_productos         NUMERIC(12, 2) NOT NULL,
    total_flete             NUMERIC(12, 2) NOT NULL,
    max_cuotas              SMALLINT NOT NULL,
    uso_voucher             BOOLEAN NOT NULL,
    puntaje_resena_promedio NUMERIC(4, 2),
    es_resena_negativa      BOOLEAN,
    dias_aprobacion         NUMERIC(10, 2),
    dias_despacho_vendedor  NUMERIC(10, 2),
    dias_transito_correo    NUMERIC(10, 2),
    dias_entrega_total      NUMERIC(10, 2),
    dias_demora             NUMERIC(10, 2),
    es_entrega_tardia       BOOLEAN,
    es_multivendedor        BOOLEAN NOT NULL,
    es_primer_pedido        BOOLEAN NOT NULL
);

CREATE TABLE silver.clientes_consolidados (
    id_cliente_unico           TEXT PRIMARY KEY,
    estado                     VARCHAR(2),
    region                     TEXT NOT NULL,
    primera_compra_fecha       DATE,
    elegible_recompra          BOOLEAN NOT NULL,
    es_cliente_recurrente      BOOLEAN NOT NULL,
    primera_compra_fue_tardia  BOOLEAN,
    puntaje_primera_review     NUMERIC(4, 2),
    uso_voucher_primera_compra BOOLEAN NOT NULL,
    categoria_primera_compra   TEXT NOT NULL
);

CREATE TABLE silver.items_pedido_limpios (
    id_pedido           TEXT NOT NULL,
    id_item_pedido      INTEGER NOT NULL,
    id_cliente_unico    TEXT NOT NULL,
    estado_pedido       TEXT NOT NULL,
    fecha_compra        TIMESTAMP,
    id_producto         TEXT NOT NULL,
    id_vendedor         TEXT NOT NULL,
    precio              NUMERIC(12, 2) NOT NULL,
    valor_flete         NUMERIC(12, 2) NOT NULL,
    valor_total_item    NUMERIC(12, 2) NOT NULL,
    ratio_flete         NUMERIC(10, 4),
    despacho_en_termino BOOLEAN,
    PRIMARY KEY (id_pedido, id_item_pedido)
);
"""


def _map_region(estado_series: pd.Series) -> pd.Series:
    return estado_series.map(UF_TO_REGION).fillna("Desconocida")


def _rango_cuotas(max_cuotas: pd.Series, sin_pago_mask: pd.Series) -> pd.Series:
    out = pd.Series("1 cuota", index=max_cuotas.index, dtype="object")
    out.loc[max_cuotas.between(2, 3)] = "2-3 cuotas"
    out.loc[max_cuotas.between(4, 6)] = "4-6 cuotas"
    out.loc[max_cuotas.between(7, 12)] = "7-12 cuotas"
    out.loc[max_cuotas > 12] = "13+ cuotas"
    out.loc[sin_pago_mask] = "Sin pago"
    return out


def _fast_mode_by_group(df: pd.DataFrame, key: str, col: str) -> pd.Series:
    sub = df[[key, col]].dropna(subset=[col])
    if sub.empty:
        return pd.Series(dtype="object")
    counts = (
        sub.groupby([key, col], sort=False)
        .size()
        .reset_index(name="_n")
        .sort_values([key, "_n", col], ascending=[True, False, True])
        .drop_duplicates(key)
    )
    return counts.set_index(key)[col]


def _clean_geolocalizacion(geo_raw: pd.DataFrame) -> pd.DataFrame:
    df = geo_raw.copy()
    df["prefijo_codigo_postal"] = df["prefijo_codigo_postal"].astype("string").str.strip()
    df = df[df["prefijo_codigo_postal"].notna() & (df["prefijo_codigo_postal"] != "")]
    df["ciudad"] = df["ciudad"].astype("string").str.strip().str.lower()
    df["estado"] = df["estado"].astype("string").str.strip().str.upper()

    valid_mask = df["latitud"].between(-34.0, 5.5) & df["longitud"].between(-74.0, -34.0)
    coords = (
        df.loc[valid_mask]
        .groupby("prefijo_codigo_postal", sort=False)[["latitud", "longitud"]]
        .median()
    )
    counts = df.groupby("prefijo_codigo_postal", sort=False).size().rename("puntos_origen")
    ciudad_mode = _fast_mode_by_group(df, "prefijo_codigo_postal", "ciudad").rename("ciudad")
    estado_mode = _fast_mode_by_group(df, "prefijo_codigo_postal", "estado").rename("estado")

    out = pd.concat([counts, coords, ciudad_mode, estado_mode], axis=1).reset_index()
    out["puntos_origen"] = out["puntos_origen"].astype("int64")
    out["region"] = _map_region(out["estado"])
    return out[
        [
            "prefijo_codigo_postal",
            "latitud",
            "longitud",
            "ciudad",
            "estado",
            "region",
            "puntos_origen",
        ]
    ]


def _clean_vendedores(vendedores_raw: pd.DataFrame) -> pd.DataFrame:
    v = vendedores_raw.copy()
    v["prefijo_codigo_postal"] = v["prefijo_codigo_postal"].astype("string").str.strip()
    v["ciudad"] = v["ciudad"].astype("string").str.strip().str.lower()
    v["estado"] = v["estado"].astype("string").str.strip().str.upper()
    v["region"] = _map_region(v["estado"])
    return v[["id_vendedor", "prefijo_codigo_postal", "ciudad", "estado", "region"]]


def _clean_productos(productos_raw: pd.DataFrame) -> pd.DataFrame:
    p = productos_raw.copy()
    p["categoria"] = (
        p["nombre_categoria"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("sin_categoria")
    )
    peso = pd.to_numeric(p["peso_g"], errors="coerce")
    p["peso_g"] = peso.where(peso > 0).astype("Int64")
    return p[["id_producto", "categoria", "peso_g"]]


def _clean_resenas(resenas_raw: pd.DataFrame) -> pd.DataFrame:
    r = resenas_raw.copy()
    r["puntaje_num"] = pd.to_numeric(r["puntaje"], errors="coerce")
    agg = (
        r.groupby("id_pedido", sort=False)
        .agg(
            cantidad_resenas=("id_resena", "count"),
            puntaje_resena_promedio=("puntaje_num", "mean"),
            puntaje_resena_minimo=("puntaje_num", "min"),
        )
        .reset_index()
    )
    agg["cantidad_resenas"] = agg["cantidad_resenas"].astype("int64")
    agg["puntaje_resena_promedio"] = agg["puntaje_resena_promedio"].round(2)
    agg["puntaje_resena_minimo"] = agg["puntaje_resena_minimo"].astype("Int64")
    neg = pd.Series(pd.NA, index=agg.index, dtype="boolean")
    has_score = agg["puntaje_resena_minimo"].notna()
    neg.loc[has_score] = agg.loc[has_score, "puntaje_resena_minimo"] <= 2
    agg["es_resena_negativa"] = neg
    return agg


def _clean_pedidos(
    pedidos_raw: pd.DataFrame,
    clientes_raw: pd.DataFrame,
    items_raw: pd.DataFrame,
    pagos_raw: pd.DataFrame,
    resenas_clean: pd.DataFrame,
) -> pd.DataFrame:
    p = pedidos_raw.merge(
        clientes_raw[["id_cliente", "id_cliente_unico"]], on="id_cliente", how="inner"
    )
    p["estado_pedido"] = p["estado_pedido"].astype("string").str.strip().str.lower()

    ts_compra = pd.to_datetime(p["fecha_compra"], utc=True, format="mixed", errors="coerce")
    p["_ts_compra"] = ts_compra
    p = p.sort_values(
        ["id_cliente_unico", "_ts_compra", "id_pedido"],
        ascending=[True, True, True],
        na_position="last",
    ).reset_index(drop=True)
    p["es_primer_pedido"] = (~p.duplicated("id_cliente_unico", keep="first")).astype("boolean")

    ts_compra = p["_ts_compra"]
    ts_aprob = pd.to_datetime(p["fecha_aprobacion"], utc=True, format="mixed", errors="coerce")
    ts_transp = pd.to_datetime(
        p["fecha_entrega_transportista"], utc=True, format="mixed", errors="coerce"
    )
    ts_entrega = pd.to_datetime(
        p["fecha_entrega_cliente"], utc=True, format="mixed", errors="coerce"
    )
    ts_estimada = pd.to_datetime(
        p["fecha_entrega_estimada"], utc=True, format="mixed", errors="coerce"
    )

    p["dias_aprobacion"] = np.where(
        ts_aprob.notna() & (ts_aprob >= ts_compra),
        ((ts_aprob - ts_compra).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    p["dias_despacho_vendedor"] = np.where(
        ts_transp.notna() & ts_aprob.notna() & (ts_transp >= ts_aprob),
        ((ts_transp - ts_aprob).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    p["dias_transito_correo"] = np.where(
        ts_entrega.notna() & ts_transp.notna() & (ts_entrega >= ts_transp),
        ((ts_entrega - ts_transp).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    delivered_ok = (p["estado_pedido"] == "entregado") & ts_entrega.notna()
    p["dias_entrega_total"] = np.where(
        delivered_ok & (ts_entrega >= ts_compra),
        ((ts_entrega - ts_compra).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    p["dias_demora"] = np.where(
        delivered_ok & ts_estimada.notna(),
        ((ts_entrega - ts_estimada).dt.total_seconds() / 86400.0).round(2),
        np.nan,
    )
    tardia = pd.Series(pd.NA, index=p.index, dtype="boolean")
    tardia_mask = delivered_ok & ts_estimada.notna()
    tardia.loc[tardia_mask] = ts_entrega.loc[tardia_mask] > ts_estimada.loc[tardia_mask]
    p["es_entrega_tardia"] = tardia

    # Agregación de ítems por pedido
    items_num = items_raw.copy()
    items_num["precio"] = pd.to_numeric(items_num["precio"], errors="raise").round(2)
    items_num["valor_flete"] = pd.to_numeric(items_num["valor_flete"], errors="raise").round(2)
    items_agg = (
        items_num.groupby("id_pedido", sort=False)
        .agg(
            valor_productos=("precio", "sum"),
            total_flete=("valor_flete", "sum"),
            vendedores_distintos=("id_vendedor", "nunique"),
        )
        .reset_index()
    )

    # Agregación de pagos por pedido (incluye fila 0 = Sin pago si no hay pagos)
    pagos_num = pagos_raw.copy()
    pagos_num["secuencia_pago"] = pd.to_numeric(pagos_num["secuencia_pago"], errors="raise").astype("int64")
    pagos_num["cuotas_pago"] = pd.to_numeric(pagos_num["cuotas_pago"], errors="coerce").fillna(0).astype("int64")
    pagos_num["valor_pago"] = pd.to_numeric(pagos_num["valor_pago"], errors="raise").round(2)
    pagos_num["tipo_pago"] = (
        pagos_num["tipo_pago"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("no_definido")
    )
    pagos_sorted = pagos_num.sort_values(
        ["id_pedido", "valor_pago", "secuencia_pago"], ascending=[True, False, True]
    )
    metodo_principal = pagos_sorted.drop_duplicates("id_pedido", keep="first")[
        ["id_pedido", "tipo_pago"]
    ].rename(columns={"tipo_pago": "metodo_pago"})
    pagos_tmp = pagos_num.assign(
        _is_voucher=pagos_num["tipo_pago"].isin({"cupon", "voucher"})
    )
    pagos_agg = (
        pagos_tmp.groupby("id_pedido", sort=False)
        .agg(
            cantidad_pagos=("secuencia_pago", "count"),
            max_cuotas=("cuotas_pago", "max"),
            uso_voucher=("_is_voucher", "any"),
        )
        .reset_index()
        .merge(metodo_principal, on="id_pedido", how="left")
    )

    out = (
        p.merge(items_agg, on="id_pedido", how="left")
        .merge(pagos_agg, on="id_pedido", how="left")
        .merge(
            resenas_clean[["id_pedido", "puntaje_resena_promedio", "es_resena_negativa"]],
            on="id_pedido",
            how="left",
        )
    )

    sin_pago = out["cantidad_pagos"].isna() | (out["cantidad_pagos"] == 0)
    out["metodo_pago"] = out["metodo_pago"].where(~sin_pago, "Sin pago")
    out["max_cuotas"] = out["max_cuotas"].fillna(0).astype("int64")
    out["rango_cuotas"] = _rango_cuotas(out["max_cuotas"], sin_pago)
    out["uso_voucher"] = out["uso_voucher"].fillna(False).astype("boolean")
    out["valor_productos"] = out["valor_productos"].fillna(0.0).round(2)
    out["total_flete"] = out["total_flete"].fillna(0.0).round(2)
    out["es_multivendedor"] = (out["vendedores_distintos"].fillna(0) > 1).astype("boolean")
    out["es_resena_negativa"] = out["es_resena_negativa"].astype("boolean")

    return out[
        [
            "id_pedido",
            "id_cliente_unico",
            "estado_pedido",
            "fecha_compra",
            "metodo_pago",
            "rango_cuotas",
            "valor_productos",
            "total_flete",
            "max_cuotas",
            "uso_voucher",
            "puntaje_resena_promedio",
            "es_resena_negativa",
            "dias_aprobacion",
            "dias_despacho_vendedor",
            "dias_transito_correo",
            "dias_entrega_total",
            "dias_demora",
            "es_entrega_tardia",
            "es_multivendedor",
            "es_primer_pedido",
        ]
    ]


def _clean_items(
    items_raw: pd.DataFrame,
    pedidos_raw: pd.DataFrame,
    clientes_raw: pd.DataFrame,
) -> pd.DataFrame:
    ped = pedidos_raw[
        [
            "id_pedido",
            "id_cliente",
            "estado_pedido",
            "fecha_compra",
            "fecha_entrega_transportista",
        ]
    ].merge(clientes_raw[["id_cliente", "id_cliente_unico"]], on="id_cliente", how="inner")
    ped["estado_pedido"] = ped["estado_pedido"].astype("string").str.strip().str.lower()

    df = items_raw.merge(ped, on="id_pedido", how="inner")
    df["id_item_pedido"] = pd.to_numeric(df["id_item_pedido"], errors="raise").astype("int64")
    df["precio"] = pd.to_numeric(df["precio"], errors="raise").round(2)
    df["valor_flete"] = pd.to_numeric(df["valor_flete"], errors="raise").round(2)
    df["valor_total_item"] = (df["precio"] + df["valor_flete"]).round(2)
    df["ratio_flete"] = np.where(
        df["precio"] > 0, (df["valor_flete"] / df["precio"]).round(4), np.nan
    )

    ts_transp = pd.to_datetime(
        df["fecha_entrega_transportista"], utc=True, format="mixed", errors="coerce"
    )
    ts_limite = pd.to_datetime(
        df["fecha_limite_envio"], utc=True, format="mixed", errors="coerce"
    )
    despacho_ok = pd.Series(pd.NA, index=df.index, dtype="boolean")
    valid = ts_transp.notna() & ts_limite.notna()
    despacho_ok.loc[valid] = ts_transp.loc[valid] <= ts_limite.loc[valid]
    df["despacho_en_termino"] = despacho_ok

    return df[
        [
            "id_pedido",
            "id_item_pedido",
            "id_cliente_unico",
            "estado_pedido",
            "fecha_compra",
            "id_producto",
            "id_vendedor",
            "precio",
            "valor_flete",
            "valor_total_item",
            "ratio_flete",
            "despacho_en_termino",
        ]
    ]


def _clean_clientes(
    clientes_raw: pd.DataFrame,
    pedidos_clean: pd.DataFrame,
    items_clean: pd.DataFrame,
    productos_clean: pd.DataFrame,
) -> pd.DataFrame:
    c = clientes_raw[["id_cliente_unico", "estado"]].copy()
    c["estado"] = c["estado"].astype("string").str.strip().str.upper()

    # Último estado del cliente según su pedido más reciente
    p_dt = pedidos_clean[
        [
            "id_pedido",
            "id_cliente_unico",
            "fecha_compra",
            "es_primer_pedido",
            "es_entrega_tardia",
            "puntaje_resena_promedio",
            "uso_voucher",
        ]
    ].copy()
    p_dt["_ts"] = pd.to_datetime(p_dt["fecha_compra"], utc=True, format="mixed", errors="coerce")

    cli_orders = pedidos_clean[["id_cliente_unico", "id_pedido"]].merge(
        clientes_raw[["id_cliente_unico", "estado"]].drop_duplicates("id_cliente_unico", keep="last"),
        on="id_cliente_unico",
        how="left",
    )
    cli_estado = cli_orders.drop_duplicates("id_cliente_unico")[["id_cliente_unico", "estado"]].copy()
    cli_estado["estado"] = cli_estado["estado"].astype("string").str.strip().str.upper()
    cli_estado["region"] = _map_region(cli_estado["estado"])

    agg = (
        p_dt.groupby("id_cliente_unico", sort=False)
        .agg(
            total_pedidos=("id_pedido", "count"),
            primera_compra_ts=("_ts", "min"),
        )
        .reset_index()
    )
    agg["primera_compra_fecha"] = agg["primera_compra_ts"].dt.strftime("%Y-%m-%d")
    agg["elegible_recompra"] = (
        agg["primera_compra_ts"] <= pd.Timestamp("2018-03-31 23:59:59+00:00")
    ).astype("boolean")
    agg["es_cliente_recurrente"] = (agg["total_pedidos"] > 1).astype("boolean")

    # Atributos de la primera compra de cada cliente
    first_orders = p_dt.loc[p_dt["es_primer_pedido"] == True, [
        "id_cliente_unico",
        "id_pedido",
        "es_entrega_tardia",
        "puntaje_resena_promedio",
        "uso_voucher",
    ]].rename(
        columns={
            "es_entrega_tardia": "primera_compra_fue_tardia",
            "puntaje_resena_promedio": "puntaje_primera_review",
            "uso_voucher": "uso_voucher_primera_compra",
        }
    )

    first_items = (
        items_clean[["id_pedido", "id_item_pedido", "id_producto", "precio"]]
        .merge(productos_clean[["id_producto", "categoria"]], on="id_producto", how="left")
        .sort_values(["id_pedido", "precio", "id_item_pedido"], ascending=[True, False, True])
        .drop_duplicates("id_pedido", keep="first")[["id_pedido", "categoria"]]
        .rename(columns={"categoria": "categoria_primera_compra"})
    )

    out = (
        agg.merge(cli_estado, on="id_cliente_unico", how="left")
        .merge(first_orders, on="id_cliente_unico", how="left")
        .merge(first_items, on="id_pedido", how="left")
    )
    out["categoria_primera_compra"] = out["categoria_primera_compra"].fillna("sin_categoria")
    out["uso_voucher_primera_compra"] = out["uso_voucher_primera_compra"].fillna(False).astype("boolean")
    out["primera_compra_fue_tardia"] = out["primera_compra_fue_tardia"].astype("boolean")

    return out[
        [
            "id_cliente_unico",
            "estado",
            "region",
            "primera_compra_fecha",
            "elegible_recompra",
            "es_cliente_recurrente",
            "primera_compra_fue_tardia",
            "puntaje_primera_review",
            "uso_voucher_primera_compra",
            "categoria_primera_compra",
        ]
    ]


def run_step2(
    dsn: str,
    *,
    local_lake_dir: Path | None = None,
    s3_bucket: str | None = None,
    snapshot_date: str | None = None,
) -> dict[str, int]:
    """Ejecuta toda la limpieza Bronze -> Silver en Python, carga `silver.*` y exporta snapshot."""
    str_zip = {"prefijo_codigo_postal": "string"}
    with psycopg.connect(dsn, autocommit=False) as conn:
        geo_raw = read_table_df(conn, "bronze", "geolocalizacion", dtype=str_zip)
        geo_clean = _clean_geolocalizacion(geo_raw)
        del geo_raw
        gc.collect()

        vendedores_raw = read_table_df(conn, "bronze", "vendedores", dtype=str_zip)
        vendedores_clean = _clean_vendedores(vendedores_raw)
        del vendedores_raw

        productos_raw = read_table_df(conn, "bronze", "productos")
        productos_clean = _clean_productos(productos_raw)
        del productos_raw

        resenas_raw = read_table_df(conn, "bronze", "resenas_pedido")
        resenas_clean = _clean_resenas(resenas_raw)
        del resenas_raw
        gc.collect()

        clientes_raw = read_table_df(conn, "bronze", "clientes", dtype=str_zip)
        pedidos_raw = read_table_df(conn, "bronze", "pedidos")
        items_raw = read_table_df(conn, "bronze", "items_pedido")
        pagos_raw = read_table_df(conn, "bronze", "pagos_pedido")

        pedidos_clean = _clean_pedidos(
            pedidos_raw, clientes_raw, items_raw, pagos_raw, resenas_clean
        )
        items_clean = _clean_items(items_raw, pedidos_raw, clientes_raw)
        clientes_clean = _clean_clientes(
            clientes_raw, pedidos_clean, items_clean, productos_clean
        )
        del clientes_raw, pedidos_raw, items_raw, pagos_raw
        gc.collect()

        with conn.cursor() as cur:
            cur.execute(SILVER_DDL)

        tables: list[tuple[str, pd.DataFrame]] = [
            ("geolocalizacion_limpia", geo_clean),
            ("vendedores_limpios", vendedores_clean),
            ("productos_limpios", productos_clean),
            ("resenas_por_pedido", resenas_clean),
            ("pedidos_limpios", pedidos_clean),
            ("clientes_consolidados", clientes_clean),
            ("items_pedido_limpios", items_clean),
        ]
        counts: dict[str, int] = {}
        for name, df in tables:
            n = copy_df_to_table(conn, df, "silver", name)
            counts[name] = n
            print(f"  [OK] silver.{name}: {n:,} filas")
        conn.commit()

        manifest = publish_layer_snapshot(
            tables,
            layer="silver",
            local_lake_dir=local_lake_dir,
            s3_bucket=s3_bucket,
            snapshot_date=snapshot_date,
        )
        if manifest is not None:
            dest = f"s3://{s3_bucket}/silver/{manifest['snapshot_date']}" if s3_bucket else str(local_lake_dir / "silver" / manifest["snapshot_date"])
            print(f"  [OK] Snapshot silver exportado -> {dest} ({manifest['total_bytes_gz'] / 1024 / 1024:.2f} MB)")
    return counts


def main() -> int:
    load_project_envs()
    parser = argparse.ArgumentParser(description="Paso 2: Limpieza Bronze -> Silver en Python.")
    parser.add_argument("--dsn", default=None)
    parser.add_argument("--lake-dir", type=Path, default=None)
    parser.add_argument("--s3-bucket", default=os.environ.get("S3_BUCKET"))
    parser.add_argument("--snapshot-date", default=None)
    args = parser.parse_args()
    s3_bucket = None if args.lake_dir is not None else (args.s3_bucket or None)
    run_step2(
        build_dw_dsn(args.dsn),
        local_lake_dir=args.lake_dir,
        s3_bucket=s3_bucket,
        snapshot_date=args.snapshot_date,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
