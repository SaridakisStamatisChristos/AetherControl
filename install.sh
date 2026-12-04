#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py="${AETHER_PYTHON:-python3}"
"$py" -m venv "$root/.venv"
venv="$root/.venv/bin/python"
if [[ "${1:-}" == "--offline" ]]; then
  [[ $# == 2 ]] || { echo "Usage: install.sh --offline WHEELHOUSE" >&2; exit 2; }
  "$venv" "$root/scripts/verify_wheelhouse.py" "$2"
  "$venv" -m pip install --disable-pip-version-check --no-index --find-links "$2" --constraint "$2/requirements.txt" "aethercontrol[studio]==1.0.0rc1"
else
  tag="$("$venv" -c 'import sys; print(f"{sys.platform}-py{sys.version_info.major}{sys.version_info.minor}")')"
  constraints="$root/requirements/$tag.txt"
  args=()
  [[ ! -f "$constraints" ]] || args+=(--constraint "$constraints")
  "$venv" -m pip install --disable-pip-version-check "${args[@]}" "$root[studio]"
fi
