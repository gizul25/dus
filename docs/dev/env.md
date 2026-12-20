# Reproducible environment

```sh
docker compose down
docker compose up -d --build

# If you want colored highlighted logs. Install `grc` package from your distro.
cd .logs
# Note: it retrieves latest 100 logs at first, so they are not chronological between containers
docker compose logs -f -n 100 2>&1 | tee $(date -Iseconds).log | grcat conf.dockerlog
# No previous logs
docker compose logs -f -n 0 2>&1 | tee $(date -Iseconds).log | grcat conf.dockerlog
```

Grouped commands for easy copying. Also has benefit that logs run immediately.
```sh
docker compose up -d --build
cd .logs
docker compose logs -f -n 0 2>&1 | tee $(date -Iseconds).log | grcat conf.dockerlog
```

```sh
docker compose exec kafka /bin/bash
cd ~/kafka_2.13-4.3.1
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_create --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_delete --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe

docker compose exec backend1 /bin/bash
source .venv-backend/bin/activate
uv run --active app/tools/seed_users.py
```

Creating desks:
![alt text](image.png)
At this point already desk height control should work as expected.

See which Desk REST API desks are available:
```sh
docker compose exec backend1 /bin/bash
source .venv-backend/bin/activate
uv run --active app/tools/desk_sim_data.py
```

Now for the users, you need to create profiles and health preferences.
```sh
docker compose exec backend1 /bin/bash
source .venv-backend/bin/activate
uv run --active app/tools/setup_user.py test-user
uv run --active app/tools/setup_user.py admin-user
```

When checking in, the timer should start automatically, but need to refresh page now. Before checking out, make sure to pause the timer.

Make sure you use "Remember me" when logging in to prevent randomly losing sessions.

Sometimes, due to various reasons, desk data ingestion timers might get lost, so to restart desk data ingestion, run:
```sh
docker compose exec backend1 /bin/bash
source .venv-backend/bin/activate
# Replace it with actual desk ID
uv run --active app/tools/start_desk_ingestion.py 2bc6573a-79d6-48f0-bd6f-06870dd7739d
```

Stop Docker Compose:
```sh
docker compose stop
```