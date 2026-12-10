#!/usr/bin/env bash
# Construye el archivo ZIP del Lambda Layer de psycopg[binary] para Python 3.12 (x86_64).
# Salida: lambda/dist/psycopg-layer-py312-x86_64.zip
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="$SCRIPT_DIR/dist"
OUT_ZIP="$DIST_DIR/psycopg-layer-py312-x86_64.zip"

mkdir -p "$DIST_DIR"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

mkdir -p "$TMP_DIR/python"

echo "Instalando psycopg[binary] para manylinux2014_x86_64 (Python 3.12)..."
python3 -m pip install \
  --quiet \
  --disable-pip-version-check \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  --target "$TMP_DIR/python" \
  "psycopg[binary]>=3.2.0"

# Limpiar archivos innecesarios para reducir tamaño del Layer
find "$TMP_DIR/python" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

rm -f "$OUT_ZIP"
python3 - "$TMP_DIR" "$OUT_ZIP" <<'EOF'
import os
import sys
import zipfile
from pathlib import Path

root = Path(sys.argv[1])
out_zip = Path(sys.argv[2])

with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for path in sorted(root.rglob("*")):
        if path.is_file():
            zf.write(path, path.relative_to(root))
EOF

SIZE_HUMAN="$(du -h "$OUT_ZIP" | cut -f1)"
echo "[OK] Lambda Layer generado: $OUT_ZIP ($SIZE_HUMAN)"
