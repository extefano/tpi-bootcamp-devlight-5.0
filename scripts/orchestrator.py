"""Paso 0 (Orchestrator): Load Bronze -> Cleaning Silver -> Transform Gold -> Notificar.

Orquesta los 3 scripts ETL en Python:
  1. scripts/etl/step1_load_bronze.py  (Load -> bronze.*)
  2. scripts/etl/step2_clean_silver.py (Cleaning -> silver.*)
  3. scripts/etl/step3_transform_gold.py (Transform + Cuadratura -> gold.*)

Diseñado para ejecutarse de manera idéntica:
  - En Local (Windows/Linux): leyendo snapshots de --local-dir ./data/bronze
  - En AWS EC2 (vía SSM Run Command): leyendo de S3 con IAM Instance Profile
    y publicando el resultado en Amazon SNS si SNS_TOPIC_ARN está definido.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.etl.common import build_dw_dsn, load_project_envs  # noqa: E402
from scripts.etl.step1_load_bronze import run_step1  # noqa: E402
from scripts.etl.step2_clean_silver import run_step2  # noqa: E402
from scripts.etl.step3_transform_gold import run_step3  # noqa: E402

LOG_DIR = REPO_ROOT / "logs"


def _notify(subject: str, message: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / "pipeline.log"
    timestamp = datetime.now(timezone.utc).isoformat()
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"[{timestamp}] {subject}\n{message}\n{'-' * 60}\n")

    topic_arn = os.environ.get("SNS_TOPIC_ARN", "").strip()
    if topic_arn:
        try:
            import boto3

            boto3.client("sns").publish(
                TopicArn=topic_arn,
                Subject=subject[:100],
                Message=message,
            )
            print(f"[SNS] Notificación enviada a {topic_arn}")
        except Exception as exc:  # pragma: no cover
            print(f"[WARN] No se pudo enviar SNS: {exc}", file=sys.stderr)


def main() -> int:
    load_project_envs()

    parser = argparse.ArgumentParser(
        description="Orquestador Medallion en Python: Bronze -> Silver -> Gold."
    )
    parser.add_argument("--local-dir", type=Path, default=None)
    parser.add_argument(
        "--lake-dir",
        type=Path,
        default=None,
        help="Carpeta raíz local del Data Lake (ej. ./data) para exportar silver/ y gold/.",
    )
    parser.add_argument("--s3-bucket", default=None)
    parser.add_argument("--s3-prefix", default=os.environ.get("S3_PREFIX", "bronze"))
    parser.add_argument("--snapshot-date", default=None)
    parser.add_argument("--dsn", default=None)
    parser.add_argument(
        "--skip-bronze",
        action="store_true",
        help="Salta Paso 1 (Bronze) y re-ejecuta Silver + Gold.",
    )
    args = parser.parse_args()

    local_lake_dir = args.lake_dir
    if local_lake_dir is None and args.local_dir is not None:
        local_lake_dir = (
            args.local_dir.parent if args.local_dir.name == "bronze" else args.local_dir
        )
    elif local_lake_dir is None and args.s3_bucket is None and (REPO_ROOT / "data" / "bronze").is_dir():
        if args.skip_bronze:
            local_lake_dir = REPO_ROOT / "data"

    env_bucket = (os.environ.get("S3_BUCKET") or "").strip()
    if not env_bucket or "<" in env_bucket or "cambiar" in env_bucket.lower():
        env_bucket = ""

    effective_s3_bucket = (
        None
        if local_lake_dir is not None or args.local_dir is not None
        else ((args.s3_bucket or env_bucket or "").strip() or None)
    )

    t0 = time.monotonic()
    try:
        dw_dsn = build_dw_dsn(args.dsn)

        if not args.skip_bronze:
            print("=== Paso 1 (Python): Load -> BRONZE ===")
            run_step1(
                dsn=dw_dsn,
                local_dir=args.local_dir,
                s3_bucket=effective_s3_bucket,
                s3_prefix=args.s3_prefix,
                snapshot_date=args.snapshot_date,
            )

        print("=== Paso 2 (Python/pandas): Cleaning -> SILVER ===")
        run_step2(
            dw_dsn,
            local_lake_dir=local_lake_dir,
            s3_bucket=effective_s3_bucket,
            snapshot_date=args.snapshot_date,
        )

        print("=== Paso 3 (Python/pandas): Transform -> GOLD + Cuadratura ===")
        summary_rows = run_step3(
            dw_dsn,
            local_lake_dir=local_lake_dir,
            s3_bucket=effective_s3_bucket,
            snapshot_date=args.snapshot_date,
        )
        print("  [OK] Cuadratura Bronze <-> Gold verificada:")
        summary_lines = []
        for tabla, filas, monto in summary_rows:
            monto_txt = f" | monto_ref={monto:,.2f}" if monto is not None else ""
            line = f"    - {tabla}: {filas:,} filas{monto_txt}"
            print(line)
            summary_lines.append(line)

        elapsed = time.monotonic() - t0
        body = (
            f"Pipeline Medallion Olist (Python) completado con éxito en {elapsed:.1f}s.\n"
            + "\n".join(summary_lines)
        )
        _notify("[OK] Olist Medallion ELT (Python)", body)
        print(f"=== Pipeline completado en {elapsed:.1f}s ===")
        return 0
    except Exception as exc:
        elapsed = time.monotonic() - t0
        err_msg = f"Fallo en el pipeline Medallion tras {elapsed:.1f}s: {exc}"
        _notify("[ERROR] Olist Medallion ELT (Python)", err_msg)
        print(f"[ERROR] {err_msg}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
