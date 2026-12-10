#!/usr/bin/env bash
# Source from Bash/WSL: source lab/activate.sh
LAB_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$LAB_ROOT" || return 1
if [ ! -f .venv/bin/activate ]; then
  echo 'Missing Linux .venv; complete setup first.' >&2
  return 1
fi
source .venv/bin/activate
if [ -f workspace/.env ]; then
  export LOGIX_API_KEY="$(sed -n 's/^LOGIX_API_KEY=//p' workspace/.env | tr -d '\r')"
fi
unset LAB_ROOT
