#!/bin/sh
# Linux/macOS: gera o executável do MOTRIZ para este sistema (dist_executavel/MOTRIZ)
cd "$(dirname "$0")" && python3 ferramentas/gerar_executavel.py "$@"
