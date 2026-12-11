Start ingesting data for a desk:
```sh
docker compose exec backend1 /bin/bash
source .venv-backend/bin/activate
uv run --active app/tools/kafka_events.py
```

- https://www.python-httpx.org/api/#response