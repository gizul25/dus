#!/bin/sh

set -e

. "$HOME/.local/bin/env"

cd /home/user/wifi2ble-box-simulator
uv venv --seed --allow-existing
. ".venv/bin/activate"
exec uv run --active simulator/main.py --port 7080