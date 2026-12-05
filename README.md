# tpi-bootcamp-devlight-5.0

Trabajo Práctico Integrador — Bootcamp Devlight 5.0.

## Estructura del repositorio

- `.agents/plugins/rtk/`: plugin de [RTK](https://github.com/rtk-ai/rtk) para Google Antigravity (reescritura automática de comandos vía `PreToolUse`).
- `AGENTS.md`: reglas para agentes de IA (uso obligatorio de RTK cuando está instalado y degradación elegante si falta).
- `scripts/check-rtk.ps1` y `scripts/check-rtk.sh`: verificación automática de instalación y ahorro de tokens.

---

## RTK (recomendado — obligatorio para agentes si está instalado)

[RTK](https://github.com/rtk-ai/rtk) resume la salida de los comandos antes de que la lea el agente, y así gasta menos tokens. **El repo funciona igual sin él.**

Cuando un colaborador trabaja con agentes de IA en este proyecto, el uso de RTK es **obligatorio si está instalado** (configurado automáticamente en `.agents/plugins/rtk/` y `AGENTS.md`), y si no está instalado el entorno avisa sin bloquear la ejecución.

### Instalación y configuración en Windows

```powershell
winget install rtk-ai.rtk
winget install BurntSushi.ripgrep.MSVC
rtk init -g
rtk init -g --agent antigravity
rtk gain
```

> **Nota:** Reiniciá tu terminal o IDE después de `winget install` para que `rtk` y `rg` queden disponibles en el `PATH`.

### Instalación en macOS / Linux

```bash
# macOS / Linux (Homebrew)
brew install rtk

# O con el script oficial
curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh

rtk init -g
rtk init -g --agent antigravity
rtk gain
```

### Verificación automática

Podés comprobar que RTK, `ripgrep` y el plugin de Antigravity están listos antes de empezar a trabajar:

**Windows (PowerShell):**

```powershell
./scripts/check-rtk.ps1
# Modo estricto (falla con código 1 si falta RTK):
./scripts/check-rtk.ps1 -Strict
```

**macOS / Linux / Git Bash:**

```bash
./scripts/check-rtk.sh
# Modo estricto (falla con código 1 si falta RTK):
./scripts/check-rtk.sh --strict
```