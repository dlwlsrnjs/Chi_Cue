#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export CHI_CUE_BATCH="${CHI_CUE_BATCH:-agent80}"
exec python3 -u batch80.py "$@"
