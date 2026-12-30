#!/usr/bin/env bash
# Instala el estudio en macOS o Linux. Uso: bash setup.sh
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Instala FFmpeg: 'brew install ffmpeg' o 'sudo apt install ffmpeg'"; exit 1; }
command -v uv >/dev/null || { echo "Instala uv: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
[ -d .venv ] || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python pip -r requirements.txt
.venv/bin/python studio/studio.py doctor || echo 'Falta algo. Blender 5+: https://www.blender.org/download/ (o indica su ruta en studio.local.json)'
