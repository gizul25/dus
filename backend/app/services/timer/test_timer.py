from datetime import datetime, timezone

import pytest
import httpx
from aiokafka import AIOKafkaConsumer

# create, get
# create, delete
# create, delete, delete
# get (empty)
# create (invalid)
# delete (empty)
# triggering event
# set timer, restart, trigger
# creating 5 timers under 2 instances
# set 5 timers, turn off, rescale, turn on, all triggers
# rescale event (new_instance_id, new_instance_count), rehash all timestamps, send the one which do not match

# Restarting timers at startup is tested manually

BACKEND_HOSTNAME = "http://nginx:8080/api"

@pytest.fixture
def db():
    # this connects to a live running instance, so it needs to access app database, as we want to test load balancer interaction too (at least with timer service)
    with MongoClient(os.environ["MONGODB_URL"]) as mongo:
        yield mongo["appdb"]

# Load balancer can send requests to any REST API server. But we want one timer service to handle all timers for a specific ID hash. So instead we split request processing into REST API, which can be handled by any server, and Kafka side where we reroute requests based on IDs.
# This has a slight issue that inspecting state of internal timer service, which has async tasks is complicated for each instance.

@pytest.mark.anyio
async def test_timer_create_immediately():
    consumer = AIOKafkaConsumer(
        'timer_triggered',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    await consumer.start()

    timestamp = datetime.now(timezone.utc)
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': str(timestamp)
    })
    assert res.status_code == 201
    id = res.json()
    print(id)

    msg = await consumer.getone()
    print(msg)
    assert msg.value.decode('utf-8') == id

    await consumer.stop()