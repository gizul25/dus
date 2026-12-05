#!/bin/bash

set -e

. "$HOME/.local/bin/env"

uv venv .venv-backend --allow-existing
. ".venv-backend/bin/activate"

uv sync --active

export PYTHONUNBUFFERED=1
exec uv run --active uvicorn app:backend_app --host 0.0.0.0 --port 8000 --reload