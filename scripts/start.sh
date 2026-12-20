#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/backend"
if [ -z "${ATLAS_DATA:-}" ]; then
    export ATLAS_DATA="${XDG_DATA_HOME:-$HOME/.local/share}/OblivionAtlasDev"
fi
exec .venv/bin/python -m atlas.serve "$@"
