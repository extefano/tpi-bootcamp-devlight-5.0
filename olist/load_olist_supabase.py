"""Carga reproducible de Brazilian E-Commerce by Olist + Marketing Funnel en Supabase/PostgreSQL.

Descarga los CSVs oficiales desde https://github.com/mara/mara-olist-ecommerce-data
si no existen localmente, crea los esquemas `ecommerce` y `marketing`, carga los datos
mediante COPY por streaming y luego aplica PKs, FKs e índices.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

import psycopg

REPO_URL = "https://github.com/mara/mara-olist-ecommerce-data.git"
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = BASE_DIR.parent / "data" / "mara-olist"

ECOMMERCE_FILES: list[tuple[str, str]] = [
    ("olist-ecommerce/olist_customers_dataset.csv", "ecommerce.clientes"),
    ("olist-ecommerce/olist_geolocation_dataset.csv", "ecommerce.geolocalizacion"),
    ("olist-ecommerce/product_category_name_translation.csv", "ecommerce.traduccion_categorias_producto"),
    ("olist-ecommerce/olist_products_dataset.csv", "ecommerce.productos"),
    ("olist-ecommerce/olist_sellers_dataset.csv", "ecommerce.vendedores"),
    ("olist-ecommerce/olist_orders_dataset.csv", "ecommerce.pedidos"),
    ("olist-ecommerce/olist_order_items_dataset.csv", "ecommerce.items_pedido"),
    ("olist-ecommerce/olist_order_payments_dataset.csv", "ecommerce.pagos_pedido"),
    ("olist-ecommerce/olist_order_reviews_dataset.csv", "ecommerce.resenas_pedido"),
]

MARKETING_FILES: list[tuple[str, str]] = [
    ("olist-marketing-funnel/olist_marketing_qualified_leads_dataset.csv", "marketing.leads_calificados"),
    ("olist-marketing-funnel/olist_closed_deals_dataset.csv", "marketing.acuerdos_cerrados"),
]


def ensure_olist_data(data_dir: Path) -> Path:
    """Clona mara-olist-ecommerce-data si la carpeta de datos aún no existe."""
    marker = data_dir / "data" / "olist-ecommerce" / "olist_orders_dataset.csv"
    if marker.exists():
        return data_dir / "data"

    data_dir.parent.mkdir(parents=True, exist_ok=True)
    print(f"Descargando dataset Olist desde {REPO_URL} hacia {data_dir}...")
    subprocess.run(
        ["git", "clone", "--depth", "1", REPO_URL, str(data_dir)],
        check=True,
    )
    return data_dir / "data"


def execute_sql_file(conn: psycopg.Connection, sql_path: Path) -> None:
    """Ejecuta un archivo SQL completo dentro de una transacción."""
    sql = sql_path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()


def copy_csv(conn: psycopg.Connection, csv_path: Path, table_name: str) -> None:
    """Carga un CSV UTF-8 (con o sin BOM) usando COPY FROM STDIN."""
    cols = ""
    if table_name == "ecommerce.traduccion_categorias_producto":
        cols = " (nombre_categoria_portugues, nombre_categoria_ingles)"
    copy_sql = f"COPY {table_name}{cols} FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"')"
    with open(csv_path, mode="r", encoding="utf-8-sig", newline="") as f:
        with conn.cursor() as cur:
            with cur.copy(copy_sql) as copy:
                while chunk := f.read(1024 * 1024):
                    copy.write(chunk)
    conn.commit()


def print_summary(conn: psycopg.Connection, tables: list[str]) -> None:
    """Imprime conteos de filas, tamaño por tabla y tamaño total de la base."""
    print("\n=== Resumen de carga Olist ===")
    with conn.cursor() as cur:
        for tbl in tables:
            cur.execute(f"SELECT count(*), pg_size_pretty(pg_total_relation_size('{tbl}')) FROM {tbl};")
            count, size = cur.fetchone()
            print(f"  {tbl:<48} {count:>10,} filas | {size}")
        cur.execute("SELECT pg_size_pretty(pg_database_size(current_database()));")
        db_size = cur.fetchone()[0]
        print(f"\nTamaño total de la base: {db_size}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Carga Olist E-Commerce + Marketing en Supabase/PostgreSQL.")
    parser.add_argument(
        "--dsn",
        default=os.environ.get("OLIST_DSN"),
        help="Connection string PostgreSQL (Session Pooler o Direct Connection). También lee OLIST_DSN.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=f"Carpeta local para mara-olist-ecommerce-data (por defecto: {DEFAULT_DATA_DIR}).",
    )
    parser.add_argument(
        "--skip-marketing",
        action="store_true",
        help="Omitir las 2 tablas del esquema marketing y cargar solo ecommerce.",
    )
    args = parser.parse_args()

    if not args.dsn:
        print("Error: debés pasar --dsn o definir la variable de entorno OLIST_DSN.", file=sys.stderr)
        return 1

    csv_root = ensure_olist_data(args.data_dir)
    files_to_load = list(ECOMMERCE_FILES)
    if not args.skip_marketing:
        files_to_load.extend(MARKETING_FILES)

    with psycopg.connect(args.dsn, autocommit=False) as conn:
        print("1/3 Creando esquemas y tablas (01_schema.sql)...")
        execute_sql_file(conn, BASE_DIR / "01_schema.sql")

        print("2/3 Cargando CSVs vía COPY...")
        for rel_path, table_name in files_to_load:
            csv_path = csv_root / rel_path
            print(f"  -> {table_name} ({csv_path.name})")
            copy_csv(conn, csv_path, table_name)

        print("3/3 Creando PKs, FKs e índices (02_constraints_and_indexes.sql)...")
        execute_sql_file(conn, BASE_DIR / "02_constraints_and_indexes.sql")

        if args.skip_marketing:
            with conn.cursor() as cur:
                cur.execute("DROP SCHEMA IF EXISTS marketing CASCADE;")
            conn.commit()

        print_summary(conn, [tbl for _, tbl in files_to_load])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
