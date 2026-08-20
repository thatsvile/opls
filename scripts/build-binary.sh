#!/usr/bin/env bash
# Build a one-file opls binary into ./dist/opls
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -z "${PYTHON:-}" ]]; then
  if [[ -x "$ROOT/.venv/bin/python" ]]; then
    PYTHON="$ROOT/.venv/bin/python"
  else
    PYTHON="python3"
  fi
fi

echo "Using: $PYTHON"
"$PYTHON" -m pip install -e ".[build]"

rm -rf "$ROOT/build" "$ROOT/dist/opls"

"$PYTHON" -m PyInstaller --noconfirm --clean "$ROOT/opls.spec"

echo
echo "Binary: $ROOT/dist/opls"
"$ROOT/dist/opls" --version
