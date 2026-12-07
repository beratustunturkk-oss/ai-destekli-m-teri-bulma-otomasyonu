#!/usr/bin/env sh
set -eu
cd "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Python 3.12+ kurulu olmalı.' >&2
  exit 1
fi
python3 scripts/setup_local.py
exec .venv/bin/python scripts/run.py
