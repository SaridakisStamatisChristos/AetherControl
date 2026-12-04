#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 -m venv "$root/.venv"
if [[ "${1:-}" == "--offline" ]]; then
  [[ $# == 2 ]] || { echo "Usage: install.sh --offline WHEELHOUSE" >&2; exit 2; }
  "$root/.venv/bin/python" -m pip install --no-index --find-links "$2" "$root[studio]"
else
  "$root/.venv/bin/python" -m pip install "$root[studio]"
fi
