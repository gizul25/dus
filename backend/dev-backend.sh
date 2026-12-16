#!/bin/bash

set -e

. "$HOME/.local/bin/env"

uv venv .venv-backend --allow-existing
. ".venv-backend/bin/activate"

uv sync --active

export PYTHONUNBUFFERED=1

if [ "$DEBUGGER" ]; then
    exec uv run --active debugpy --listen 0.0.0.0:5678 --wait-for-client -m app
else
    exec uv run --active uvicorn \
        app:backend_app \
        --host 0.0.0.0 \
        --port 8000 \
        --reload \
        --reload-dir=/app/backend/app \
        --reload-exclude=/app/backend/app/tools \
        --log-level trace
fi

# If you want to use a debugger or a profile (e.g. pyinstrument)
# exec sleep 86400