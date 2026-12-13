"""Utilidades compartidas para los scripts ETL Python (conexión, COPY y carga)."""

from __future__ import annotations

import io
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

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


def publish_layer_snapshot(
    tables: list[tuple[str, pd.DataFrame]],
    *,
    layer: str,
    local_lake_dir: Path | None = None,
    s3_bucket: str | None = None,
    snapshot_date: str | None = None,
) -> dict[str, Any] | None:
    """Exporta las tablas de una capa (silver/gold) a .csv.gz + manifest.json en local o S3."""
    if local_lake_dir is None and not s3_bucket:
        return None

    now_utc = datetime.now(timezone.utc)
    snap_date = snapshot_date or now_utc.strftime("%Y-%m-%d")
    clean_layer = layer.strip("/")

    s3_client = None
    if s3_bucket:
        import boto3

        s3_client = boto3.client("s3")

    def _export_to_dir(out_dir: Path) -> dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        manifest_tables: list[dict[str, Any]] = []
        t0 = time.monotonic()

        for name, df in tables:
            filename = f"{name}.csv.gz"
            gz_path = out_dir / filename
            t_tbl = time.monotonic()
            df.to_csv(gz_path, index=False, na_rep="", compression="gzip")
            meta: dict[str, Any] = {
                "schema": clean_layer,
                "table": name,
                "file": filename,
                "rows": int(len(df)),
                "bytes_gz": int(gz_path.stat().st_size),
                "elapsed_ms": int((time.monotonic() - t_tbl) * 1000),
            }
            if s3_client and s3_bucket:
                s3_key = f"{clean_layer}/{snap_date}/{filename}"
                s3_client.upload_file(
                    str(gz_path),
                    s3_bucket,
                    s3_key,
                    ExtraArgs={"ContentType": "application/gzip"},
                )
                meta["s3_key"] = s3_key
            manifest_tables.append(meta)

        manifest = {
            "layer": clean_layer,
            "snapshot_date": snap_date,
            "generated_at_utc": now_utc.isoformat(),
            "table_count": len(manifest_tables),
            "total_rows": sum(t["rows"] for t in manifest_tables),
            "total_bytes_gz": sum(t["bytes_gz"] for t in manifest_tables),
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "tables": manifest_tables,
        }
        latest_pointer = {
            "layer": clean_layer,
            "snapshot_date": snap_date,
            "generated_at_utc": now_utc.isoformat(),
            "prefix": f"{clean_layer}/{snap_date}",
            "manifest_key": f"{clean_layer}/{snap_date}/manifest.json",
            "table_count": manifest["table_count"],
            "total_rows": manifest["total_rows"],
        }

        manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        latest_bytes = json.dumps(latest_pointer, indent=2, ensure_ascii=False) + "\n"

        if local_lake_dir is not None:
            (out_dir / "manifest.json").write_text(manifest_bytes, encoding="utf-8")
            (local_lake_dir / clean_layer / "latest.json").write_text(
                latest_bytes, encoding="utf-8"
            )

        if s3_client and s3_bucket:
            s3_client.put_object(
                Bucket=s3_bucket,
                Key=f"{clean_layer}/{snap_date}/manifest.json",
                Body=manifest_bytes.encode("utf-8"),
                ContentType="application/json",
            )
            s3_client.put_object(
                Bucket=s3_bucket,
                Key=f"{clean_layer}/latest.json",
                Body=latest_bytes.encode("utf-8"),
                ContentType="application/json",
            )

        return manifest

    if local_lake_dir is not None:
        return _export_to_dir(local_lake_dir / clean_layer / snap_date)

    with tempfile.TemporaryDirectory() as tmp:
        return _export_to_dir(Path(tmp))
