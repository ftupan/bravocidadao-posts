#!/bin/sh
# Prepara o gerador de cards: fontes via npm (playwright e google-chrome ja existem no ambiente).
set -e
cd "$(dirname "$0")"
[ -f package.json ] || npm init -y >/dev/null
npm i --silent @fontsource/archivo @fontsource/source-serif-4
python3 -c "import playwright" 2>/dev/null || pip install --break-system-packages -q playwright
