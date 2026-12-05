"""Carga reproducible de TERRA-REF (esquema bety) en Supabase/PostgreSQL.

1. Restaura la base lite desde db/terraref_lite.sql.gz (12 tablas completas,
   incluidas 754.653 mediciones en bety.traits, ~120 MB).
2. Agrega una muestra determinística y documentada de bety.sensor_files desde
   data/raw/dryad/sensor_data_catalogs.zip (por defecto hasta 250.000 filas),
   manteniendo la base cómoda por debajo del límite de 500 MB del plan Free.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import os
import re
import sys
import zipfile
import zlib
from collections import defaultdict
from pathlib import Path

import psycopg

DEFAULT_TERRAREF_DIR = Path(r"C:\Users\zappa\Documents\terraref_proyecto\terraref_proyecto")
HTTPS_BASE = "https://g-c42f77.12c41.a567.data.globus.org"
PRODUCTS: dict[str, str] = {
    "rgb_geotiff_plots": "RGB por parcela",
    "ir_geotiff_plots": "Térmica por parcela",
    "laser3d_las_plots": "Nube 3D por parcela",
    "rgb_fullfield": "Mosaico RGB del campo",
    "rgb_mask": "Máscara planta/suelo",
}
SITENAME_RE = re.compile(r"(MAC Field Scanner Season \d+ Range \d+ Column \d+(?: [EW])?)$")
DATE_RE = re.compile(r"/(\d{4}-\d{2}-\d{2})/")
FEATURED_DATES = {
    "2017-08-07",
    "2017-08-08",
    "2017-08-09",
    "2017-08-10",
    "2018-05-03",
    "2018-05-19",
    "2018-06-15",
    "2018-07-07",
}
SKIP_PREFIXES = ("\\restrict ", "\\unrestrict ", "SET row_security = off;")


def restore_lite_sql(conn: psycopg.Connection, sql_gz_path: Path) -> None:
    """Restaura terraref_lite.sql.gz por streaming sin depender de psql."""
    if not sql_gz_path.exists():
        raise FileNotFoundError(f"No se encontró {sql_gz_path}")

    with conn.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS bety CASCADE;")
    conn.commit()

    sql_lines: list[str] = []
    copy_blocks = 0

    def flush_sql(cur: psycopg.Cursor) -> None:
        if not sql_lines:
            return
        statement = "\n".join(sql_lines).strip()
        sql_lines.clear()
        if statement:
            cur.execute(statement)

    with gzip.open(sql_gz_path, mode="rt", encoding="utf-8", errors="replace") as fh:
        with conn.cursor() as cur:
            in_copy = False
            copy_cm = None
            copy_stream = None
            chunk_buf: list[str] = []

            for raw_line in fh:
                stripped = raw_line.rstrip("\r\n")

                if in_copy:
                    if stripped == r"\.":
                        if chunk_buf:
                            copy_stream.write("".join(chunk_buf))
                            chunk_buf.clear()
                        copy_cm.__exit__(None, None, None)
                        copy_cm = None
                        copy_stream = None
                        in_copy = False
                        continue
                    chunk_buf.append(raw_line)
                    if len(chunk_buf) >= 2000:
                        copy_stream.write("".join(chunk_buf))
                        chunk_buf.clear()
                    continue

                if not stripped or stripped.startswith("--") or stripped.startswith(SKIP_PREFIXES):
                    continue

                if stripped.startswith("COPY ") and stripped.endswith("FROM stdin;"):
                    flush_sql(cur)
                    copy_blocks += 1
                    print(f"  -> {stripped}")
                    copy_cm = cur.copy(stripped)
                    copy_stream = copy_cm.__enter__()
                    in_copy = True
                    continue

                sql_lines.append(stripped)
                if stripped.endswith(";"):
                    flush_sql(cur)

            flush_sql(cur)
    conn.commit()
    print(f"Base lite restaurada ({copy_blocks} tablas con COPY).")


def extract_candidate_sensor_rows(
    zip_path: Path,
    site_map: dict[str, int],
) -> tuple[list[tuple], dict[str, list[tuple]]]:
    """Lee sensor_data_catalogs.zip y separa filas prioritarias y estratos por producto."""
    if not zip_path.exists():
        raise FileNotFoundError(f"No se encontró {zip_path}")

    seen_paths: set[str] = set()
    priority_rows: list[tuple] = []
    buckets: dict[str, list[tuple]] = defaultdict(list)

    with zipfile.ZipFile(zip_path) as zf:
        json_names = sorted(n for n in zf.namelist() if n.endswith(".json"))
        for name in json_names:
            parts = name.split("/")
            if len(parts) < 4 or parts[2] not in PRODUCTS:
                continue
            prod = parts[2]
            label = PRODUCTS[prod]
            payload = json.loads(zf.read(name))

            for coll in payload.get("collections", {}).values():
                for ds_name, ds in coll.get("datasets", {}).items():
                    m_site = SITENAME_RE.search(ds_name)
                    sitename = m_site.group(1) if m_site else None
                    site_id = site_map.get(sitename) if sitename else None

                    # Para archivos por parcela, filtramos solo parcelas presentes en bety.sites (2017/2018)
                    if prod != "rgb_fullfield" and site_id is None:
                        continue

                    for item in ds.get("files", []):
                        rel_path = item["path"].replace("/sites/ua-mac/", "/")
                        globus_path = "/" + rel_path
                        if globus_path in seen_paths:
                            continue
                        seen_paths.add(globus_path)

                        m_date = DATE_RE.search(rel_path)
                        file_date = m_date.group(1) if m_date else None
                        if prod == "rgb_fullfield" and file_date and file_date[:4] not in {"2017", "2018"}:
                            continue

                        row = (
                            site_id,
                            prod,
                            label,
                            file_date,
                            item["name"],
                            item["size"],
                            globus_path,
                            f"{HTTPS_BASE}/{rel_path.replace(' ', '%20')}",
                        )
                        if prod == "rgb_fullfield" or file_date in FEATURED_DATES:
                            priority_rows.append(row)
                        else:
                            buckets[prod].append(row)

    return priority_rows, buckets


def build_deterministic_sample(
    priority_rows: list[tuple],
    buckets: dict[str, list[tuple]],
    limit: int,
) -> list[tuple]:
    """Construye una muestra determinística balanceada por producto hasta `limit` filas."""
    if limit <= 0:
        return []

    if len(priority_rows) >= limit:
        return sorted(priority_rows, key=lambda r: zlib.crc32(r[6].encode("utf-8")))[:limit]

    selected = list(priority_rows)
    remaining = limit - len(selected)

    active_prods = [p for p in ("ir_geotiff_plots", "laser3d_las_plots", "rgb_geotiff_plots", "rgb_mask") if buckets[p]]
    # Ordenamos cada estrato de forma determinística por hash de globus_path
    sorted_buckets = {
        p: sorted(buckets[p], key=lambda r: zlib.crc32(r[6].encode("utf-8")))
        for p in active_prods
    }

    # Cuota balanceada: primero repartimos equitativamente, luego completamos con sobrantes
    offsets = {p: 0 for p in active_prods}
    while remaining > 0 and active_prods:
        share = max(1, remaining // len(active_prods))
        next_active: list[str] = []
        for prod in active_prods:
            if remaining <= 0:
                break
            rows = sorted_buckets[prod]
            start = offsets[prod]
            take = min(share, len(rows) - start, remaining)
            if take > 0:
                selected.extend(rows[start : start + take])
                offsets[prod] = start + take
                remaining -= take
            if offsets[prod] < len(rows):
                next_active.append(prod)
        active_prods = next_active

    return selected


def copy_sensor_rows(conn: psycopg.Connection, rows: list[tuple]) -> None:
    """Inserta filas muestreadas en bety.sensor_files mediante COPY FROM STDIN."""
    if not rows:
        return

    copy_sql = (
        "COPY bety.sensor_files (site_id, product, product_label, date, file_name, size_bytes, globus_path, https_url) "
        "FROM STDIN WITH (FORMAT csv, NULL '\\N')"
    )
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    for row in rows:
        writer.writerow(["\\N" if v is None else v for v in row])
    buf.seek(0)

    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE bety.sensor_files RESTART IDENTITY;")
        with cur.copy(copy_sql) as cp:
            while chunk := buf.read(1024 * 1024):
                cp.write(chunk)
    conn.commit()


def print_summary(conn: psycopg.Connection) -> None:
    """Imprime conteos por tabla, distribución de sensor_files y tamaño total."""
    tables = [
        "bety.species",
        "bety.cultivars",
        "bety.experiments",
        "bety.sites",
        "bety.treatments",
        "bety.citations",
        "bety.methods",
        "bety.variables",
        "bety.traits",
        "bety.weather_stations",
        "bety.weather_daily",
        "bety.weather_envlog",
        "bety.sensor_files",
    ]
    print("\n=== Resumen de carga TERRA-REF ===")
    with conn.cursor() as cur:
        for tbl in tables:
            cur.execute(f"SELECT count(*), pg_size_pretty(pg_total_relation_size('{tbl}')) FROM {tbl};")
            count, size = cur.fetchone()
            print(f"  {tbl:<28} {count:>10,} filas | {size}")

        cur.execute("SELECT product, count(*) FROM bety.sensor_files GROUP BY product ORDER BY count(*) DESC;")
        prod_rows = cur.fetchall()
        if prod_rows:
            print("\nMuestra en bety.sensor_files por producto:")
            for prod, cnt in prod_rows:
                print(f"  {prod:<24} {cnt:>10,}")

        cur.execute("SELECT pg_size_pretty(pg_database_size(current_database()));")
        db_size = cur.fetchone()[0]
        print(f"\nTamaño total de la base: {db_size}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Carga TERRA-REF (lite + muestra de sensor_files) en Supabase.")
    parser.add_argument(
        "--dsn",
        default=os.environ.get("TERRAREF_DSN"),
        help="Connection string PostgreSQL (Session Pooler o Direct Connection). También lee TERRAREF_DSN.",
    )
    parser.add_argument(
        "--terraref-dir",
        type=Path,
        default=DEFAULT_TERRAREF_DIR,
        help=f"Ruta a terraref_proyecto descomprimido (por defecto: {DEFAULT_TERRAREF_DIR}).",
    )
    parser.add_argument(
        "--sensor-limit",
        type=int,
        default=250_000,
        help="Cantidad máxima de filas para bety.sensor_files (0 = solo lite, por defecto: 250000).",
    )
    args = parser.parse_args()

    if not args.dsn:
        print("Error: debés pasar --dsn o definir la variable de entorno TERRAREF_DSN.", file=sys.stderr)
        return 1

    sql_gz_path = args.terraref_dir / "db" / "terraref_lite.sql.gz"
    catalogs_zip = args.terraref_dir / "data" / "raw" / "dryad" / "sensor_data_catalogs.zip"

    with psycopg.connect(args.dsn, autocommit=False) as conn:
        print(f"1/3 Restaurando base lite desde {sql_gz_path}...")
        restore_lite_sql(conn, sql_gz_path)

        if args.sensor_limit > 0:
            print(f"2/3 Extrayendo muestra determinística de sensor_files (límite={args.sensor_limit:,})...")
            with conn.cursor() as cur:
                cur.execute("SELECT sitename, id FROM bety.sites;")
                site_map = dict(cur.fetchall())

            priority_rows, buckets = extract_candidate_sensor_rows(catalogs_zip, site_map)
            sample_rows = build_deterministic_sample(priority_rows, buckets, args.sensor_limit)
            print(
                f"  -> Prioritarias: {len(priority_rows):,} | "
                f"Total muestreado: {len(sample_rows):,} filas -> cargando vía COPY..."
            )
            copy_sensor_rows(conn, sample_rows)
        else:
            print("2/3 Omitiendo sensor_files (--sensor-limit 0).")

        print("3/3 Verificando conteos y tamaño en Supabase...")
        print_summary(conn)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
