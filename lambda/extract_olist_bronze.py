"""Extracción Capa Bronze: Supabase OLTP -> AWS S3 (.csv.gz + manifest.json).

Diseñado para ejecutarse tanto en AWS Lambda (Python 3.14 en producción; compatible con 3.12, fuera de VPC) como
localmente vía CLI para pruebas sin necesidad de credenciales AWS.

Variables de entorno (Lambda / CLI):
  - OLIST_RO_DSN      : DSN PostgreSQL de solo lectura (fallback: OLIST_DSN)
  - S3_BUCKET         : Nombre del bucket S3 de destino (requerido en modo S3)
  - S3_PREFIX         : Prefijo base en S3 (por defecto: "bronze")
  - INCLUDE_MARKETING : "true" para incluir marketing.* (por defecto: "false")

Variables opcionales (solo Lambda — "Trigger + Load" y avisos):
  - EC2_INSTANCE_ID      : si está definida, al terminar la extracción se envía
                           por AWS SSM (Run Command) la orden de correr
                           scripts/orchestrator.py en esa EC2.
  - EC2_REPO_DIR         : carpeta del repo en la EC2
                           (por defecto: /home/ubuntu/tpi-bootcamp-devlight-5.0)
  - TRIGGER_ORCHESTRATOR : "false" para extraer sin disparar la EC2 (por defecto: "true").
                           El evento puede sobrescribirlo con {"trigger_orchestrator": false}.
  - SNS_TOPIC_ARN        : si está definida, se publica un aviso cuando la Lambda falla
                           (el aviso de OK/ERROR del pipeline lo envía orchestrator.py).
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg

ECOMMERCE_TABLES: list[tuple[str, str]] = [
    ("ecommerce", "clientes"),
    ("ecommerce", "geolocalizacion"),
    ("ecommerce", "traduccion_categorias_producto"),
    ("ecommerce", "productos"),
    ("ecommerce", "vendedores"),
    ("ecommerce", "pedidos"),
    ("ecommerce", "items_pedido"),
    ("ecommerce", "pagos_pedido"),
    ("ecommerce", "resenas_pedido"),
]

MARKETING_TABLES: list[tuple[str, str]] = [
    ("marketing", "leads_calificados"),
    ("marketing", "acuerdos_cerrados"),
]


def _is_truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "si", "on"}


def _get_tables(include_marketing: bool) -> list[tuple[str, str]]:
    tables = list(ECOMMERCE_TABLES)
    if include_marketing:
        tables.extend(MARKETING_TABLES)
    return tables


def _export_table_gz(
    conn: psycopg.Connection,
    schema: str,
    table: str,
    dest_path: Path,
) -> dict[str, Any]:
    """Exporta una tabla vía COPY TO STDOUT en streaming hacia un .csv.gz."""
    t0 = time.monotonic()
    with conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {schema}.{table};")
        row_count = int(cur.fetchone()[0])

        copy_sql = (
            f"COPY {schema}.{table} TO STDOUT "
            "WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"')"
        )
        with gzip.open(dest_path, mode="wb", compresslevel=6) as gz_file:
            buf = bytearray()
            with cur.copy(copy_sql) as copy:
                for chunk in copy:
                    buf.extend(chunk)
                    if len(buf) >= 65536:
                        gz_file.write(buf)
                        buf.clear()
            if buf:
                gz_file.write(buf)

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    size_bytes = dest_path.stat().st_size
    return {
        "schema": schema,
        "table": table,
        "file": dest_path.name,
        "rows": row_count,
        "bytes_gz": size_bytes,
        "elapsed_ms": elapsed_ms,
    }


def extract_bronze(
    *,
    dsn: str,
    include_marketing: bool = False,
    s3_bucket: str | None = None,
    s3_prefix: str = "bronze",
    local_out: Path | None = None,
    snapshot_date: str | None = None,
) -> dict[str, Any]:
    """Ejecuta la extracción consistente (REPEATABLE READ) hacia S3 o disco local."""
    if not s3_bucket and not local_out:
        raise ValueError("Debés configurar S3_BUCKET o pasar --local-out para pruebas locales.")

    now_utc = datetime.now(timezone.utc)
    snap_date = snapshot_date or now_utc.strftime("%Y-%m-%d")
    clean_prefix = s3_prefix.strip("/")
    tables = _get_tables(include_marketing)

    s3_client = None
    if s3_bucket:
        import boto3  # Incluido por defecto en AWS Lambda runtime

        s3_client = boto3.client("s3")

    t_start = time.monotonic()
    manifest_tables: list[dict[str, Any]] = []

    def _run_in_dir(work_dir: Path) -> None:
        with psycopg.connect(dsn, autocommit=False) as conn:
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;")
                cur.execute("SET LOCAL statement_timeout = 0;")

            for schema, table in tables:
                filename = f"{table}.csv.gz" if schema == "ecommerce" else f"{schema}__{table}.csv.gz"
                gz_path = work_dir / filename
                meta = _export_table_gz(conn, schema, table, gz_path)

                if s3_client and s3_bucket:
                    s3_key = f"{clean_prefix}/{snap_date}/{filename}"
                    s3_client.upload_file(
                        str(gz_path),
                        s3_bucket,
                        s3_key,
                        ExtraArgs={"ContentType": "application/gzip"},
                    )
                    meta["s3_key"] = s3_key
                    gz_path.unlink(missing_ok=True)

                manifest_tables.append(meta)

            conn.rollback()

    if local_out is not None:
        out_dir = local_out / snap_date
        out_dir.mkdir(parents=True, exist_ok=True)
        _run_in_dir(out_dir)
    else:
        with tempfile.TemporaryDirectory(prefix="olist_bronze_") as tmp:
            _run_in_dir(Path(tmp))

    total_rows = sum(item["rows"] for item in manifest_tables)
    total_bytes = sum(item["bytes_gz"] for item in manifest_tables)
    manifest = {
        "snapshot_date": snap_date,
        "extracted_at_utc": now_utc.isoformat(),
        "include_marketing": include_marketing,
        "table_count": len(manifest_tables),
        "total_rows": total_rows,
        "total_bytes_gz": total_bytes,
        "elapsed_ms": int((time.monotonic() - t_start) * 1000),
        "tables": manifest_tables,
    }

    latest_pointer = {
        "snapshot_date": snap_date,
        "extracted_at_utc": now_utc.isoformat(),
        "prefix": f"{clean_prefix}/{snap_date}",
        "manifest_key": f"{clean_prefix}/{snap_date}/manifest.json",
        "table_count": len(manifest_tables),
        "total_rows": total_rows,
    }

    if local_out is not None:
        (local_out / snap_date / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        (local_out / "latest.json").write_text(
            json.dumps(latest_pointer, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    if s3_client and s3_bucket:
        s3_client.put_object(
            Bucket=s3_bucket,
            Key=f"{clean_prefix}/{snap_date}/manifest.json",
            Body=json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )
        s3_client.put_object(
            Bucket=s3_bucket,
            Key=f"{clean_prefix}/latest.json",
            Body=json.dumps(latest_pointer, indent=2, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
        )

    return manifest


def _publish_sns(subject: str, message: str) -> None:
    """Publica un aviso en Amazon SNS si SNS_TOPIC_ARN está configurado."""
    topic_arn = os.environ.get("SNS_TOPIC_ARN", "").strip()
    if not topic_arn:
        return
    try:
        import boto3

        boto3.client("sns").publish(TopicArn=topic_arn, Subject=subject[:100], Message=message)
    except Exception as exc:  # pragma: no cover
        print(f"[WARN] No se pudo enviar SNS: {exc}")


def _trigger_orchestrator(s3_bucket: str, s3_prefix: str, snapshot_date: str) -> str | None:
    """Ordena a la EC2 (vía SSM Run Command) correr el orquestador Medallion.

    No espera a que termine: el aviso de OK/ERROR lo publica orchestrator.py en SNS.
    """
    instance_id = os.environ.get("EC2_INSTANCE_ID", "").strip()
    if not instance_id:
        return None
    repo_dir = os.environ.get("EC2_REPO_DIR", "/home/ubuntu/tpi-bootcamp-devlight-5.0")
    command = (
        f"sudo -u ubuntu bash -lc 'cd {repo_dir} && .venv/bin/python scripts/orchestrator.py "
        f"--s3-bucket {s3_bucket} --s3-prefix {s3_prefix} --snapshot-date {snapshot_date}'"
    )
    import boto3

    response = boto3.client("ssm").send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunShellScript",
        Comment=f"Olist Medallion ELT - snapshot {snapshot_date}"[:100],
        TimeoutSeconds=600,
        Parameters={"commands": [command], "executionTimeout": ["1800"]},
    )
    return response["Command"]["CommandId"]


def lambda_handler(event: dict[str, Any] | None, context: Any) -> dict[str, Any]:
    """Entrypoint oficial de AWS Lambda: Extract -> S3 -> (SSM) Trigger + Load en EC2."""
    event = event or {}
    try:
        dsn = os.environ.get("OLIST_RO_DSN") or os.environ.get("OLIST_DSN")
        if not dsn:
            raise RuntimeError("Falta la variable de entorno OLIST_RO_DSN.")

        s3_bucket = event.get("s3_bucket") or os.environ.get("S3_BUCKET")
        s3_prefix = event.get("s3_prefix") or os.environ.get("S3_PREFIX", "bronze")
        include_marketing = (
            bool(event["include_marketing"])
            if "include_marketing" in event
            else _is_truthy(os.environ.get("INCLUDE_MARKETING", "false"))
        )
        snapshot_date = event.get("snapshot_date")
        trigger = (
            bool(event["trigger_orchestrator"])
            if "trigger_orchestrator" in event
            else _is_truthy(os.environ.get("TRIGGER_ORCHESTRATOR", "true"))
        )

        manifest = extract_bronze(
            dsn=dsn,
            include_marketing=include_marketing,
            s3_bucket=s3_bucket,
            s3_prefix=s3_prefix,
            snapshot_date=snapshot_date,
        )
        print(json.dumps(manifest, ensure_ascii=False))

        command_id = None
        if trigger and s3_bucket:
            command_id = _trigger_orchestrator(
                s3_bucket, s3_prefix.strip("/"), manifest["snapshot_date"]
            )
            if command_id:
                print(f"[SSM] Orden enviada a la EC2 (CommandId={command_id})")

        return {"statusCode": 200, "body": manifest, "ssm_command_id": command_id}
    except Exception as exc:
        _publish_sns(
            "[ERROR] Olist Lambda extracción Bronze",
            f"La Lambda de extracción falló antes de completar el disparo del pipeline: {exc}",
        )
        raise


def _load_dotenv_if_present() -> None:
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


def main() -> int:
    _load_dotenv_if_present()
    parser = argparse.ArgumentParser(
        description="Extrae tablas OLTP de Supabase a archivos .csv.gz (S3 o local)."
    )
    parser.add_argument(
        "--dsn",
        default=os.environ.get("OLIST_RO_DSN") or os.environ.get("OLIST_DSN"),
        help="DSN PostgreSQL (lee OLIST_RO_DSN o OLIST_DSN).",
    )
    parser.add_argument(
        "--s3-bucket",
        default=os.environ.get("S3_BUCKET"),
        help="Bucket S3 de destino (si no se usa --local-out).",
    )
    parser.add_argument(
        "--s3-prefix",
        default=os.environ.get("S3_PREFIX", "bronze"),
        help="Prefijo S3 (por defecto: bronze).",
    )
    parser.add_argument(
        "--local-out",
        type=Path,
        default=None,
        help="Carpeta local para pruebas sin subir a S3.",
    )
    parser.add_argument(
        "--include-marketing",
        action="store_true",
        default=_is_truthy(os.environ.get("INCLUDE_MARKETING", "false")),
        help="Incluir las 2 tablas de marketing.* además de ecommerce.*.",
    )
    parser.add_argument(
        "--snapshot-date",
        default=None,
        help="Fecha de partición YYYY-MM-DD (por defecto: fecha UTC actual).",
    )
    args = parser.parse_args()

    if not args.dsn:
        raise SystemExit("Error: definí OLIST_RO_DSN / OLIST_DSN o pasá --dsn.")

    manifest = extract_bronze(
        dsn=args.dsn,
        include_marketing=args.include_marketing,
        s3_bucket=args.s3_bucket if not args.local_out else None,
        s3_prefix=args.s3_prefix,
        local_out=args.local_out,
        snapshot_date=args.snapshot_date,
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
