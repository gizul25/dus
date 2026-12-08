import logging
import os
from datetime import datetime, timezone, timedelta
import asyncio

import httpx
import uuid
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, Field
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from aiokafka import AIOKafkaConsumer
from ..kafka import kafka_consumer_add

logger = logging.getLogger(__name__)

NEXT_REALTIME_DESK_FETCH_FREQ_S = 5
# TODO: update
NEXT_PERIODIC_DESK_FETCH_FREQ_S = 10

class LastDeskAPIFetch(BaseModel):
    # Matches desk ID
    id: str = Field(alias="_id")
    # TODO: add index for this field
    next_realtime_desk_fetch_timer_id: str = Field(...)
    next_periodic_desk_fetch_timer_id: str = Field(...)
    desk_last_fetched_error_time_s: int | None = Field(...)

class RealtimeDeskAPIData(BaseModel):
    id: str = Field(alias="_id")
    desk_id: str = Field(...)
    # Technically, automatically generated ID by MongoDB has timestamp information, but to keep consistency with existing codebase, timestamp is stored separately.
    timestamp: datetime = Field(...)
    desk_height_mm: int = Field(...)
    speed_mms: int = Field(...)

class PeriodicDeskAPIData(BaseModel):
    id: str = Field(alias="_id")
    desk_id: str = Field(...)
    # Technically, automatically generated ID by MongoDB has timestamp information, but to keep consistency with existing codebase, timestamp is stored separately.
    timestamp: datetime = Field(...)
    device_name: str = Field(...)
    manufacturer: str = Field(...)
    status: str = Field(...)
    is_position_lost: bool = Field(...)
    is_overload_protection_up: bool = Field(...)
    is_overload_protection_down: bool = Field(...)
    is_anti_collision: bool = Field(...)

# TODO: other services are not initialized here, do not call them
async def lifespan_start(app: FastAPI):
    app.desk_rest_api_url = os.environ["DESK_REST_API_URL"]
    app.desk_rest_api_key = os.environ["DESK_REST_API_KEY"]
    app.backend_hostname = os.environ["BACKEND_HOSTNAME"]
    # TODO: cleanup
    app.http_client = httpx.AsyncClient()
    consumer = AIOKafkaConsumer(
        # TODO: on_desk_create/on_desk_update should trigger desk_data_ingestion_init_desk
        "timer_triggered", "desk_data_ingestion_init_desk",
        group_id="desk_data_ingestion",
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    
    await kafka_consumer_add(app, consumer, process_kafka_messages)

async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    col = app.db.last_desk_api_fetch
    async for msg in consumer:
        logger.info(f'kafka msg: {msg}')
        logger.info(f'kafka topic: {msg.topic}')
        match msg.topic:
            case 'timer_triggered':
                id = msg.value.decode('utf-8')
                pass
            case 'desk_data_ingestion_init_desk':
                desk_id = msg.value.decode('utf-8')
                await on_init_desk(app, desk_id)

def get_desks():
    # TODO: replace mock with proper DeskService call
    return [
        {
            "_id": "1-2-3-4",
            "desk_rest_id": "cd:fb:1a:53:fb:e6"
        },
        {
            "_id": "5-6-7-8",
            "desk_rest_id": "70:9e:d5:e7:8c:98"
        }
    ]

async def on_init_desk(app: FastAPI, desk_id: str):
    logger.info(f'Init for desk {desk_id}')
    col = app.db.last_desk_api_fetch

    # Any errors here will cause leaking timer resource
    next_realtime_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_REALTIME_DESK_FETCH_FREQ_S)
    logging.info(f'url: {app.backend_hostname}/timer/')

    res = await app.http_client.post(f'{app.backend_hostname}/timer/', json={
        'trigger_timestamp': str(next_realtime_desk_fetch_timestamp)
    })
    assert res.status_code == 201
    next_realtime_desk_fetch_timer_id = res.json()

    next_periodic_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S)
    logging.info(f'url2: {app.backend_hostname}/timer/')
    res = await app.http_client.post(f'{app.backend_hostname}/timer/', json={
        'trigger_timestamp': str(next_periodic_desk_fetch_timestamp)
    })
    assert res.status_code == 201
    next_periodic_desk_fetch_timer_id = res.json()

    last_desk_api_fetch = LastDeskAPIFetch(
        _id=desk_id,
        next_realtime_desk_fetch_timer_id=next_realtime_desk_fetch_timer_id,
        next_periodic_desk_fetch_timer_id=next_periodic_desk_fetch_timer_id,
        desk_last_fetched_error_time_s=None,
    )

    # In case of race condition, write first, drop others
    try:
        last_desk_api_fetch = jsonable_encoder(last_desk_api_fetch)
        last_desk_api_fetch = col.insert_one(last_desk_api_fetch)
    except DuplicateKeyError:
        logger.warning(f'Failed to insert new LastDeskAPIFetch for desk {desk_id}')
        return
    logger.info(f'Inserted new LastDeskAPIFetch for desk {desk_id}')

async def on_realtime_desk_fetch(app: FastAPI, id: str):
    logger.info(f"Periodic timer fetch processing for {id}")
    pass
    # TODO

    # desk_rest_id = "" # TODO
    # # TODO: request only subset of required fields
    # res = httpx.get(f'{app.desk_rest_api_url}/{app.desk_rest_api_key}/desks/{desk_rest_id}')
    # # TODO: error handling to desk issues service
    # assert res.status_code == 200
    # data = res.json()

async def on_periodic_desk_fetch(app: FastAPI, id: str):
    # TODO: service interruption here will break refreshing timer behaviour
    # TODO: timer is now technically [process time + timer duration], not [timer duration]
    logger.info(f"Periodic timer fetch processing for {id}")
    col = app.db.last_desk_api_fetch
    try:
        res = httpx.get(f'{app.desk_rest_api_url}/{app.desk_rest_api_key}/desks/{desk_rest_id}')
        logger.info(f"periodic timer fetch: {res}")
    finally:
        logger.info(f'on_periodic_desk_fetch setting new timer for {id}')

        fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S)
        res = httpx.post(f'{app.backend_hostname}/timer/', json={
            'trigger_timestamp': str(fetch_timestamp)
        })
        assert res.status_code == 201
        timer_id = res.json()

        update_result = col.update_one(
            {"_id": id},
            {"$set": {
                "next_periodic_desk_fetch_timer_id": timer_id
            }}
        )
        if update_result.modified_count == 0:
            logger.warning(f"Failed to update periodic timer for {id}")
        else:
            logger.info(f"Updated periodic timer for {id}")