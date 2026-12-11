"""Paso 1 (Load Script): Carga snapshots Bronze (.csv.gz) hacia schema `bronze`."""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import psycopg

from scripts.etl.common import build_dw_dsn, load_project_envs


def resolve_local_snapshot(local_dir: Path, snapshot_date: str | None = None) -> Path:
    """Resuelve la carpeta del snapshot local a partir de manifest.json o latest.json."""
    if (local_dir / "manifest.json").is_file():
        return local_dir
    if snapshot_date:
        candidate = local_dir / snapshot_date
        if not (candidate / "manifest.json").is_file():
            raise FileNotFoundError(f"No existe manifest.json en {candidate}")
        return candidate
    latest_file = local_dir / "latest.json"
    if not latest_file.is_file():
        raise FileNotFoundError(f"No se encontró latest.json ni manifest.json en {local_dir}")
    latest = json.loads(latest_file.read_text(encoding="utf-8"))
    candidate = local_dir / latest["snapshot_date"]
    if not (candidate / "manifest.json").is_file():
        raise FileNotFoundError(f"No existe manifest.json en {candidate}")
    return candidate


def download_s3_snapshot(
    bucket: str, prefix: str, snapshot_date: str | None, dest_dir: Path
) -> Path:
    """Descarga un snapshot Bronze completo desde Amazon S3 hacia dest_dir."""
    import boto3

    s3 = boto3.client("s3")
    clean_prefix = prefix.strip("/")
    if not snapshot_date:
        latest_obj = s3.get_object(Bucket=bucket, Key=f"{clean_prefix}/latest.json")
        latest = json.loads(latest_obj["Body"].read().decode("utf-8"))
        snapshot_date = latest["snapshot_date"]

    snap_prefix = f"{clean_prefix}/{snapshot_date}/"
    paginator = s3.get_paginator("list_objects_v2")
    downloaded = 0
    for page in paginator.paginate(Bucket=bucket, Prefix=snap_prefix):
        for obj in page.get("Contents", []):
            key = obj["Key"]
            filename = Path(key).name
            if not filename:
                continue
            s3.download_file(bucket, key, str(dest_dir / filename))
            downloaded += 1

    if downloaded == 0 or not (dest_dir / "manifest.json").is_file():
        raise FileNotFoundError(f"Snapshot incompleto en s3://{bucket}/{snap_prefix}")
    return dest_dir


def load_bronze_from_dir(conn: psycopg.Connection, snap_dir: Path) -> list[dict[str, Any]]:
    """Carga las 9 tablas ecommerce en `bronze.*` y valida conteos vs manifest.json."""
    manifest = json.loads((snap_dir / "manifest.json").read_text(encoding="utf-8"))
    loaded: list[dict[str, Any]] = []

    for item in manifest["tables"]:
        if item["schema"] != "ecommerce":
            continue
        table = item["table"]
        gz_path = snap_dir / item["file"]
        expected_rows = int(item["rows"])
        if not gz_path.is_file():
            raise FileNotFoundError(f"Falta archivo Bronze: {gz_path}")

        with conn.cursor() as cur:
            cur.execute(f"TRUNCATE TABLE bronze.{table};")
            copy_sql = (
                f"COPY bronze.{table} FROM STDIN "
                "WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"')"
            )
            with gzip.open(gz_path, mode="rb") as gz_file:
                with cur.copy(copy_sql) as copy:
                    while chunk := gz_file.read(65536):
                        copy.write(chunk)

            actual_rows = int(
                cur.execute(f"SELECT count(*) FROM bronze.{table};").fetchone()[0]
            )
            if actual_rows != expected_rows:
                raise RuntimeError(
                    f"Conteo inválido en bronze.{table}: esperado={expected_rows}, cargado={actual_rows}"
                )
        conn.commit()
        loaded.append({"table": table, "rows": actual_rows})
        print(f"  [OK] bronze.{table}: {actual_rows:,} filas")

    return loaded


def run_step1(
    *,
    dsn: str,
    local_dir: Path | None = None,
    s3_bucket: str | None = None,
    s3_prefix: str = "bronze",
    snapshot_date: str | None = None,
) -> list[dict[str, Any]]:
    """Ejecuta el Paso 1 completo (local o S3)."""
    with psycopg.connect(dsn, autocommit=False) as conn:
        if local_dir is not None:
            snap_dir = resolve_local_snapshot(local_dir, snapshot_date)
            return load_bronze_from_dir(conn, snap_dir)
        if s3_bucket:
            with tempfile.TemporaryDirectory() as tmp:
                snap_dir = download_s3_snapshot(
                    s3_bucket, s3_prefix, snapshot_date, Path(tmp)
                )
                return load_bronze_from_dir(conn, snap_dir)
    raise ValueError("Indicá --local-dir o --s3-bucket (o S3_BUCKET en .env).")


def main() -> int:
    load_project_envs()
    parser = argparse.ArgumentParser(description="Paso 1: Carga snapshot hacia schema bronze.")
    parser.add_argument("--local-dir", type=Path, default=None)
    parser.add_argument("--s3-bucket", default=os.environ.get("S3_BUCKET"))
    parser.add_argument("--s3-prefix", default=os.environ.get("S3_PREFIX", "bronze"))
    parser.add_argument("--snapshot-date", default=None)
    parser.add_argument("--dsn", default=None)
    args = parser.parse_args()

    run_step1(
        dsn=build_dw_dsn(args.dsn),
        local_dir=args.local_dir,
        s3_bucket=args.s3_bucket,
        s3_prefix=args.s3_prefix,
        snapshot_date=args.snapshot_date,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
