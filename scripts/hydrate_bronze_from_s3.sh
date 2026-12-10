#!/usr/bin/env bash
# Hidrata el schema `bronze` del Postgres DW (Docker) desde AWS S3 usando el
# IAM Instance Profile de la EC2 (sin credenciales AWS estáticas), o desde una
# carpeta local (--local-dir) para pruebas sin AWS.
#
# Uso en EC2:
#   ./scripts/hydrate_bronze_from_s3.sh
#   ./scripts/hydrate_bronze_from_s3.sh --date 2026-12-10
#
# Uso local (con salida de lambda/extract_olist_bronze.py --local-out):
#   ./scripts/hydrate_bronze_from_s3.sh --local-dir ./tmp_bronze/2026-12-10
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"
DOCKER_ENV="$REPO_ROOT/infra/docker/.env"

if [ -f "$DOCKER_ENV" ]; then
  set -a
  # shellcheck disable=SC1090
  source "$DOCKER_ENV"
  set +a
fi

S3_BUCKET="${S3_BUCKET:-}"
S3_PREFIX="${S3_PREFIX:-bronze}"
SNAP_DATE=""
LOCAL_DIR=""
CONTAINER_NAME="${DW_CONTAINER_NAME:-olist-postgres-dw}"
PG_USER="${DW_POSTGRES_USER:-olist_dw}"
PG_DB="${DW_POSTGRES_DB:-olist_dw}"

while [ $# -gt 0 ]; do
  case "$1" in
    --bucket) S3_BUCKET="$2"; shift 2 ;;
    --prefix) S3_PREFIX="$2"; shift 2 ;;
    --date) SNAP_DATE="$2"; shift 2 ;;
    --local-dir) LOCAL_DIR="$2"; shift 2 ;;
    --container) CONTAINER_NAME="$2"; shift 2 ;;
    -h|--help)
      sed -n '2,12p' "$0"
      exit 0
      ;;
    *) echo "Argumento desconocido: $1" >&2; exit 1 ;;
  esac
done

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

if [ -n "$LOCAL_DIR" ]; then
  WORK_DIR="$LOCAL_DIR"
else
  if [ -z "$S3_BUCKET" ]; then
    echo "Error: definí S3_BUCKET en infra/docker/.env o pasá --bucket <nombre>." >&2
    exit 1
  fi
  CLEAN_PREFIX="${S3_PREFIX#/}"
  CLEAN_PREFIX="${CLEAN_PREFIX%/}"

  if [ -z "$SNAP_DATE" ]; then
    echo "Leyendo último snapshot desde s3://$S3_BUCKET/$CLEAN_PREFIX/latest.json..."
    aws s3 cp "s3://$S3_BUCKET/$CLEAN_PREFIX/latest.json" "$TMP_DIR/latest.json" --only-show-errors
    SNAP_DATE="$(python3 -c "import json; print(json.load(open('$TMP_DIR/latest.json'))['snapshot_date'])")"
  fi

  S3_SNAP_URI="s3://$S3_BUCKET/$CLEAN_PREFIX/$SNAP_DATE"
  echo "Descargando snapshot $S3_SNAP_URI hacia $TMP_DIR..."
  aws s3 cp "$S3_SNAP_URI/" "$TMP_DIR/" --recursive --only-show-errors
  WORK_DIR="$TMP_DIR"
fi

MANIFEST="$WORK_DIR/manifest.json"
if [ ! -f "$MANIFEST" ]; then
  echo "Error: no se encontró manifest.json en $WORK_DIR." >&2
  exit 1
fi

echo "=== Hidratando schema bronze en contenedor $CONTAINER_NAME ($PG_DB) ==="

python3 - "$MANIFEST" <<'EOF' | while IFS=$'\t' read -r schema table filename expected_rows; do
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for item in data["tables"]:
    if item["schema"] == "ecommerce":
        print(f"{item['schema']}\t{item['table']}\t{item['file']}\t{item['rows']}")
EOF
  GZ_FILE="$WORK_DIR/$filename"
  if [ ! -f "$GZ_FILE" ]; then
    echo "Error: falta el archivo $GZ_FILE" >&2
    exit 1
  fi

  echo "  -> bronze.$table (esperado: $expected_rows filas)"
  docker exec -i "$CONTAINER_NAME" psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" -c "TRUNCATE TABLE bronze.$table;" >/dev/null
  gzip -dc "$GZ_FILE" | docker exec -i "$CONTAINER_NAME" psql -v ON_ERROR_STOP=1 -U "$PG_USER" -d "$PG_DB" \
    -c "COPY bronze.$table FROM STDIN WITH (FORMAT csv, HEADER true, DELIMITER ',', QUOTE '\"');" >/dev/null

  actual_rows="$(docker exec -i "$CONTAINER_NAME" psql -tA -U "$PG_USER" -d "$PG_DB" -c "SELECT count(*) FROM bronze.$table;")"
  if [ "$actual_rows" != "$expected_rows" ]; then
    echo "[ERROR] Conteo no coincide en bronze.$table: esperado=$expected_rows, cargado=$actual_rows" >&2
    exit 1
  fi
  echo "     [OK] bronze.$table = $actual_rows filas verificadas"
done

echo "=== Hidratación Bronze completada al 100 % ==="
