#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# == 0 ]]; then set -- studio; fi
exec "$root/.venv/bin/python" -m aethercontrol "$@"
