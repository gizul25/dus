#!/bin/sh

set -e

. "$HOME/.local/bin/env"

cd /app/infra/vendor/wifi2ble-box-simulator
uv venv --seed --allow-existing
. ".venv/bin/activate"
exec uv run --active simulator/main.py --port 7080  --desk-poweroff-chance 0 --desks 0