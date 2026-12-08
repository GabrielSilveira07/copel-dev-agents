#!/bin/sh
# Escolhe o Python disponível (Linux: python3; Windows/Git Bash: python) e repassa o stdin.
DIR=$(dirname "$0")
PY=$(command -v python3 2>/dev/null || command -v python 2>/dev/null)
if [ -z "$PY" ]; then
  echo "guarda LGPD: Python não encontrado; verificação não executada." >&2
  exit 0
fi
exec "$PY" "$DIR/lgpd.py"
