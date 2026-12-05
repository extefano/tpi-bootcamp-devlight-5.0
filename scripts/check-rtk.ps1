<#
.SYNOPSIS
    Verifica si RTK (Rust Token Killer) y ripgrep están instalados y configurados.
.DESCRIPTION
    Por defecto informa el estado y devuelve código 0 incluso si falta RTK
    ("el repo funciona igual sin él"). Usá -Strict para exigir RTK y devolver código 1 si falta.
#>
[CmdletBinding()]
param(
    [switch]$Strict
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [Console]::OutputEncoding

$rtkCmd = Get-Command rtk -ErrorAction SilentlyContinue
$rgCmd = Get-Command rg -ErrorAction SilentlyContinue
$repoRoot = Split-Path -Parent $PSScriptRoot
$workspacePlugin = Join-Path $repoRoot ".agents\plugins\rtk\hooks.json"
$globalPlugin = Join-Path $env:USERPROFILE ".gemini\config\plugins\rtk\hooks.json"

Write-Output "=== Verificación de RTK ==="

if ($rgCmd) {
    $rgVersion = (& rg --version | Select-Object -First 1)
    Write-Output "[OK] ripgrep: $rgVersion"
} else {
    Write-Output "[WARN] ripgrep (rg) no encontrado. Instalalo con: winget install BurntSushi.ripgrep.MSVC"
}

if (Test-Path $workspacePlugin) {
    Write-Output "[OK] Plugin de Antigravity en el repo: .agents/plugins/rtk/hooks.json"
} else {
    Write-Output "[WARN] Falta .agents/plugins/rtk/hooks.json. Ejecutá: rtk init --agent antigravity"
}

if (Test-Path $globalPlugin) {
    Write-Output "[OK] Plugin global de Antigravity: $globalPlugin"
} else {
    Write-Output "[INFO] Plugin global de Antigravity no detectado (opcional si usás el del repo)."
}

if ($rtkCmd) {
    $rtkVersion = (& rtk --version)
    Write-Output "[OK] RTK instalado: $rtkVersion"
    Write-Output ""
    & rtk gain
    exit 0
}

Write-Output ""
Write-Output "[AVISO] RTK no está instalado en este equipo."
Write-Output "El repositorio funciona igual sin él, pero se recomienda instalarlo para ahorrar tokens:"
Write-Output "  winget install rtk-ai.rtk"
Write-Output "  winget install BurntSushi.ripgrep.MSVC"
Write-Output "  rtk init -g"
Write-Output "  rtk init -g --agent antigravity"
Write-Output "  rtk gain"

if ($Strict) {
    Write-Output ""
    Write-Output "[ERROR] Modo estricto activo (-Strict): RTK es obligatorio."
    exit 1
}

exit 0
