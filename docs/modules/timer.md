# Timer service

Timer uses fixed topic partitions, but by default, only one partition is created. To create multiple partitions, you need to do it manually:
```sh
docker exec -it dus-kafka-1 /bin/bash
cd ~/kafka_2.13-4.3.1
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_create --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --topic timer_delete --alter --partitions 2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --describe
```
Look at backend logs to verify that multiple Kafka partitions are used.
If you forget to create partitions, backend-1 container will eat up insane amounts of CPU (~50-70%), because it will try to assign itself
repeatedly to a partition, which does not exist.

In case you need to profile Python backend:
- https://pyinstrument.readthedocs.io/en/stable/guide.html#profile-a-python-script

Debugging Python scripts:
```sh
docker exec -it dus-backend0-1 /bin/bash
source .venv-backend/bin/activate
uv pip install debugpy
uv run --active -m debugpy --listen 0.0.0.0:5678 --wait-for-client app/tools/kafka_events.py
# Add breakpoints in app/tools/kafka_events.py, Press F5 in VSCode
# Having file app/tools/kafka_events.py current active in VSCode is not necessary for debugging to work properly.
``` 

Set `DEBUGGER: 1` as environment variable in `docker-compose.yaml`, then run:
```sh
docker compose up --build backend0
^C
docker compose up --build backend0
# Remote attach from VSCode now, like above
```