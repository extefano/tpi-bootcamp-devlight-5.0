#!/usr/bin/env sh
# Verifica si RTK (Rust Token Killer) y ripgrep están instalados y configurados.
# Por defecto devuelve 0 ("el repo funciona igual sin él").
# Usá --strict para exigir RTK y devolver código 1 si falta.

set -eu

STRICT=0
if [ "${1:-}" = "--strict" ]; then
  STRICT=1
fi

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
WORKSPACE_PLUGIN="$REPO_ROOT/.agents/plugins/rtk/hooks.json"
GLOBAL_PLUGIN="$HOME/.gemini/config/plugins/rtk/hooks.json"

echo "=== Verificación de RTK ==="

if command -v rg >/dev/null 2>&1; then
  echo "[OK] ripgrep: $(rg --version | head -n 1)"
else
  echo "[WARN] ripgrep (rg) no encontrado."
fi

if [ -f "$WORKSPACE_PLUGIN" ]; then
  echo "[OK] Plugin de Antigravity en el repo: .agents/plugins/rtk/hooks.json"
else
  echo "[WARN] Falta .agents/plugins/rtk/hooks.json. Ejecutá: rtk init --agent antigravity"
fi

if [ -f "$GLOBAL_PLUGIN" ]; then
  echo "[OK] Plugin global de Antigravity: $GLOBAL_PLUGIN"
else
  echo "[INFO] Plugin global de Antigravity no detectado (opcional si usás el del repo)."
fi

if command -v rtk >/dev/null 2>&1; then
  echo "[OK] RTK instalado: $(rtk --version)"
  echo ""
  rtk gain || true
  exit 0
fi

echo ""
echo "[AVISO] RTK no está instalado en este equipo."
echo "El repositorio funciona igual sin él, pero se recomienda instalarlo para ahorrar tokens:"
echo "  curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh"
echo "  rtk init -g"
echo "  rtk init -g --agent antigravity"
echo "  rtk gain"

if [ "$STRICT" -eq 1 ]; then
  echo ""
  echo "[ERROR] Modo estricto activo (--strict): RTK es obligatorio."
  exit 1
fi

exit 0
