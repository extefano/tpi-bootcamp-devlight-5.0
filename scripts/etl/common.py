"""Utilidades compartidas para los scripts ETL Python (conexión, COPY y carga)."""

from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Iterable

import pandas as pd
import psycopg

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def load_project_envs() -> None:
    """Carga variables desde .env e infra/docker/.env sin sobrescribir entorno real."""
    for env_path in (REPO_ROOT / ".env", REPO_ROOT / "infra" / "docker" / ".env"):
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def build_dw_dsn(explicit_dsn: str | None = None) -> str:
    """Construye el DSN hacia PostgreSQL DW (local o contenedor Docker)."""
    if explicit_dsn:
        return explicit_dsn
    if os.environ.get("DW_DSN"):
        return os.environ["DW_DSN"]
    user = os.environ.get("DW_POSTGRES_USER", "olist_dw")
    password = os.environ.get("DW_POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError(
            "Falta DW_POSTGRES_PASSWORD (en infra/docker/.env o variable de entorno)."
        )
    host = os.environ.get("DW_POSTGRES_HOST", "127.0.0.1")
    port = os.environ.get("DW_POSTGRES_PORT", "5432")
    db = os.environ.get("DW_POSTGRES_DB", "olist_dw")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def read_table_df(
    conn: psycopg.Connection,
    schema: str,
    table: str,
    *,
    dtype: dict[str, str] | None = None,
    parse_dates: list[str] | None = None,
) -> pd.DataFrame:
    """Lee una tabla completa desde PostgreSQL vía COPY TO STDOUT hacia DataFrame."""
    buf = io.BytesIO()
    copy_sql = (
        f"COPY {schema}.{table} TO STDOUT "
        "WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"', NULL '')"
    )
    with conn.cursor() as cur:
        with cur.copy(copy_sql) as copy:
            for chunk in copy:
                buf.write(chunk)
    buf.seek(0)
    return pd.read_csv(
        buf,
        dtype=dtype,
        parse_dates=parse_dates,
        keep_default_na=True,
    )


def parse_pg_bool(series: pd.Series) -> pd.Series:
    """Convierte booleanos de PostgreSQL COPY ('t'/'f'/True/False) a boolean nullable."""
    if pd.api.types.is_bool_dtype(series):
        return series.astype("boolean")
    mapped = series.map(
        {
            "t": True,
            "f": False,
            "true": True,
            "false": False,
            "True": True,
            "False": False,
            True: True,
            False: False,
        }
    )
    return mapped.astype("boolean")


def copy_df_to_table(
    conn: psycopg.Connection,
    df: pd.DataFrame,
    schema: str,
    table: str,
    columns: Iterable[str] | None = None,
) -> int:
    """Carga un DataFrame en PostgreSQL vía COPY FROM STDIN y retorna filas insertadas."""
    cols = list(columns) if columns is not None else list(df.columns)
    buf = io.StringIO()
    df[cols].to_csv(buf, index=False, na_rep="")
    payload = buf.getvalue().encode("utf-8")

    col_list = ", ".join(cols)
    copy_sql = (
        f"COPY {schema}.{table} ({col_list}) FROM STDIN "
        "WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"', NULL '')"
    )
    with conn.cursor() as cur:
        with cur.copy(copy_sql) as copy:
            for offset in range(0, len(payload), 65536):
                copy.write(payload[offset : offset + 65536])
        inserted = int(
            cur.execute(f"SELECT count(*) FROM {schema}.{table};").fetchone()[0]
        )
    return inserted
