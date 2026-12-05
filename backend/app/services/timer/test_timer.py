from datetime import datetime, timezone, timedelta
import asyncio

import pytest
import httpx
from aiokafka import AIOKafkaConsumer

# Restarting timers at startup is tested manually

BACKEND_HOSTNAME = "http://nginx:8080/api"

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

@pytest.mark.anyio
async def test_timer_create_future():
    consumer = AIOKafkaConsumer(
        'timer_triggered',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    await consumer.start()

    timestamp = datetime.now(timezone.utc) + timedelta(seconds=1)
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': str(timestamp)
    })
    assert res.status_code == 201
    id = res.json()
    print(id)

    await asyncio.sleep(0.3)

    records = await consumer.getmany(timeout_ms=100)
    assert records == {}

    await asyncio.sleep(1)

    records = await consumer.getmany(timeout_ms=100)
    assert len(records) == 1
    msgs = next(records.values().__iter__())
    assert len(msgs) == 1
    msg = msgs[0]
    print('msg', msg)
    assert msg.value.decode('utf-8') == id

    await consumer.stop()

@pytest.mark.anyio
async def test_timer_create_invalid():
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': "invalid str"
    })
    assert res.status_code == 422

@pytest.mark.anyio
async def test_timer_get():
    consumer = AIOKafkaConsumer(
        'timer_triggered',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    await consumer.start()

    timestamp = datetime.now(timezone.utc) + timedelta(seconds=1)
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': str(timestamp)
    })
    assert res.status_code == 201
    id = res.json()
    print(id)

    res = httpx.get(f'{BACKEND_HOSTNAME}/timer/{id}')
    assert res.status_code == 200
    timer = res.json()
    assert timer['_id'] == id

    msg = await consumer.getone()
    print(msg)
    assert msg.value.decode('utf-8') == id

    await consumer.stop()

@pytest.mark.anyio
async def test_timer_get_invalid():
    res = httpx.get(f'{BACKEND_HOSTNAME}/timer/123123')
    assert res.status_code == 404

# It might be not the most obvious behaviour, but if timer triggers immediately, it is deleted immediately too,
# and there's no time to prevent sending a trigger event.
@pytest.mark.anyio
async def test_timer_delete_immediately():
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

    res = httpx.delete(f'{BACKEND_HOSTNAME}/timer/{id}')
    assert res.status_code == 404

    await asyncio.sleep(0.2)

    records = await consumer.getmany(timeout_ms=100)
    assert len(records) == 1
    msgs = next(records.values().__iter__())
    assert len(msgs) == 1
    msg = msgs[0]
    print('msg', msg)
    assert msg.value.decode('utf-8') == id

    await consumer.stop()

@pytest.mark.anyio
async def test_timer_delete_future():
    consumer = AIOKafkaConsumer(
        'timer_triggered',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    await consumer.start()

    timestamp = datetime.now(timezone.utc) + timedelta(seconds=1)
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': str(timestamp)
    })
    assert res.status_code == 201
    id = res.json()
    print(id)

    await asyncio.sleep(0.1)

    res = httpx.delete(f'{BACKEND_HOSTNAME}/timer/{id}')
    assert res.status_code == 204

    await asyncio.sleep(0.2)

    records = await consumer.getmany(timeout_ms=100)
    assert records == {}

    await asyncio.sleep(1)

    records = await consumer.getmany(timeout_ms=100)
    assert records == {}

    await consumer.stop()

@pytest.mark.anyio
async def test_timer_delete_invalid():
    res = httpx.delete(f'{BACKEND_HOSTNAME}/timer/123123')
    assert res.status_code == 404