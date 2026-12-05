# Reglas del proyecto — Uso de RTK (Rust Token Killer)

Este repositorio incluye el plugin oficial de RTK para Google Antigravity en `.agents/plugins/rtk/`.

## Uso obligatorio cuando RTK esté instalado
- Si `rtk` está disponible en el entorno, **todos los comandos ejecutados por agentes deben pasar por RTK** para comprimir salidas y ahorrar tokens.
- En Google Antigravity, `.agents/plugins/rtk/hooks.json` reescribe automáticamente `run_command` mediante `rtk hook antigravity`.
- Si necesitás la salida completa sin filtrar porque un resultado quedó incompleto o ilegible, usá `rtk bypass <comando>` (nunca lo uses por defecto).
- Podés consultar el ahorro acumulado con `rtk gain`.

## Verificación al iniciar sesión (degradación elegante)
- Al comenzar a trabajar en este repositorio, verificá si `rtk` está disponible (`rtk --version`, o ejecutando `scripts/check-rtk.ps1` en Windows / `scripts/check-rtk.sh` en Unix).
- Si `rtk` **no** está instalado: avisá al usuario recomendando instalarlo (`winget install rtk-ai.rtk`, `winget install BurntSushi.ripgrep.MSVC`, `rtk init -g --agent antigravity` y `rtk gain`), **pero no bloquees el trabajo**: el repositorio funciona igual sin él.
