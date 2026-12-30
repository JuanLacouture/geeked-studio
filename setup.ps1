# Instala el estudio en Windows. Uso: powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Need($cmd, $id, $name) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) { return }
    Write-Host "Instalando $name..."
    winget install --id $id -e --accept-source-agreements --accept-package-agreements
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
Need "uv" "astral-sh.uv" "uv (Python)"
Need "ffmpeg" "Gyan.FFmpeg" "FFmpeg"

if (-not (Test-Path ".venv")) { uv venv --python 3.12 .venv }
uv pip install --python .venv\Scripts\python.exe pip -r requirements.txt

& .venv\Scripts\python.exe studio\studio.py doctor
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "Si falta Blender: https://www.blender.org/download/ (version 5 o superior)"
    Write-Host 'Si esta en otra carpeta, crea studio.local.json con {"blender": "D:/ruta/blender.exe"}'
}
