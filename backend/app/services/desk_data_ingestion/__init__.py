import asyncio
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from aiokafka import AIOKafkaConsumer
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from ..kafka import kafka_consumer_add

logger = logging.getLogger(__name__)

NEXT_REALTIME_DESK_FETCH_FREQ_S = 5
# TODO: update
NEXT_PERIODIC_DESK_FETCH_FREQ_S = 10

class LastDeskAPIFetch(BaseModel):
    # Matches desk ID
    id: str = Field(alias='_id')
    next_realtime_desk_fetch_timer_id: str = Field(...)
    next_periodic_desk_fetch_timer_id: str = Field(...)
    desk_last_fetched_error_time_s: int | None = Field(...)

class RealtimeDeskAPIData(BaseModel):
    id: str = Field(alias='_id')
    desk_id: str = Field(...)
    # Technically, automatically generated ID by MongoDB has timestamp information, but to keep consistency with existing codebase, timestamp is stored separately.
    timestamp: datetime = Field(...)
    desk_height_mm: int = Field(...)
    speed_mms: int = Field(...)

class PeriodicDeskAPIData(BaseModel):
    id: str = Field(alias='_id')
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

# Other services are not initialized here, do not call them
async def lifespan_start(app: FastAPI):
    app.desk_rest_api_url = os.environ['DESK_REST_API_URL']
    app.desk_rest_api_key = os.environ['DESK_REST_API_KEY']
    app.backend_hostname = os.environ['BACKEND_HOSTNAME']
    app.http_client = httpx.AsyncClient(timeout=3)
    app.db.last_desk_api_fetch.create_index("next_realtime_desk_fetch_timer_id", unique=True)
    app.db.last_desk_api_fetch.create_index("next_periodic_desk_fetch_timer_id", unique=True)
    consumer = AIOKafkaConsumer(
        # TODO: on_desk_create/on_desk_update should trigger desk_data_ingestion_init_desk
        'timer_triggered', 'desk_data_ingestion_init_desk',
        group_id='desk_data_ingestion',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    
    await kafka_consumer_add(app, consumer, process_kafka_messages)

async def lifespan_stop(app: FastAPI):
    app.http_client = None

async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    col = app.db.last_desk_api_fetch
    async with asyncio.TaskGroup() as tg:
        async for msg in consumer:
            logger.info(f'kafka msg: {msg}')
            logger.debug(f'kafka topic: {msg.topic}')
            match msg.topic:
                case 'timer_triggered':
                    timer_id = msg.value.decode('utf-8')
                    last_desk_api_fetch = col.find_one({
                        '$or': [
                            { 'next_realtime_desk_fetch_timer_id': timer_id },
                            { 'next_periodic_desk_fetch_timer_id': timer_id }
                        ]}
                    )
                    if last_desk_api_fetch is None:
                        logger.warning(f'No last desk API fetch entity found for timer ID {timer_id}')
                        continue
                    desk_id = last_desk_api_fetch['_id']
                    
                    if last_desk_api_fetch['next_realtime_desk_fetch_timer_id'] == timer_id:
                        tg.create_task(on_realtime_desk_fetch(app, desk_id))
                    if last_desk_api_fetch['next_periodic_desk_fetch_timer_id'] == timer_id:
                        tg.create_task(on_periodic_desk_fetch(app, desk_id))
                case 'desk_data_ingestion_init_desk':
                    desk_id = msg.value.decode('utf-8')
                    tg.create_task(on_init_desk(app, desk_id))

def get_desk_rest_id(app: FastAPI, desk_id: str):
    # TODO: replace mock with proper DeskService call
    desks = {
        '1-2-3-4': 'cd:fb:1a:53:fb:e6',
        '5-6-7-8': '70:9e:d5:e7:8c:98'
    }
    return desks[desk_id]

async def on_init_desk(app: FastAPI, desk_id: str):
    logger.info(f'Init for desk {desk_id}')
    col = app.db.last_desk_api_fetch

    # Any errors here will cause leaking timer resource
    next_realtime_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_REALTIME_DESK_FETCH_FREQ_S)
    logger.debug(f'url: {app.backend_hostname}/timer/')

    res = await app.http_client.post(f'{app.backend_hostname}/timer/', json={
        'trigger_timestamp': str(next_realtime_desk_fetch_timestamp)
    })
    assert res.status_code == 201
    next_realtime_desk_fetch_timer_id = res.json()

    next_periodic_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S)
    logger.debug(f'url2: {app.backend_hostname}/timer/')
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

    last_desk_api_fetch = jsonable_encoder(last_desk_api_fetch)
    logger.debug(f'last_desk_api_fetch: {last_desk_api_fetch}')
    last_desk_api_fetch = col.update_one(
        {'_id': desk_id},
        {'$set': last_desk_api_fetch},
        upsert=True
    )
    logger.info(f'Inserted new LastDeskAPIFetch for desk {desk_id}')

async def on_realtime_desk_fetch(app: FastAPI, desk_id: str):
    logger.info(f'Realtime timer fetch processing for {desk_id}')
    col = app.db.last_desk_api_fetch

    logger.debug(f'on_realtime_desk_fetch setting new timer for {desk_id}')
    fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_REALTIME_DESK_FETCH_FREQ_S)
    res = await app.http_client.post(f'{app.backend_hostname}/timer/', json={
        'trigger_timestamp': str(fetch_timestamp)
    })
    assert res.status_code == 201
    timer_id = res.json()

    update_result = col.update_one(
        {'_id': desk_id},
        {'$set': {
            'next_realtime_desk_fetch_timer_id': timer_id
        }}
    )
    if update_result.modified_count == 0:
        logger.warning(f'Failed to update realtime timer for {desk_id}')
    else:
        logger.debug(f'Updated realtime timer for {desk_id}')

    desk_rest_id = get_desk_rest_id(app, desk_id)
    res = await app.http_client.get(f'{app.desk_rest_api_url}/{app.desk_rest_api_key}/desks/{desk_rest_id}')
    assert res.status_code == 200
    logger.debug(f'realtime timer fetch: {res}')
    data = res.json()

    realtime_desk_api_data = RealtimeDeskAPIData(
        _id=str(uuid.uuid4()),
        desk_id=desk_id,
        timestamp=datetime.now(),
        desk_height_mm=data['state']['position_mm'],
        speed_mms=data['state']['speed_mms']
    )
    col = app.db.realtime_desk_api_data
    try:
        realtime_desk_api_data = jsonable_encoder(realtime_desk_api_data)
        col.insert_one(realtime_desk_api_data)
    except DuplicateKeyError:
        logger.warning(f'Duplicate ID encountered while inserting realtime desk data {desk_id}')
        return
    logger.info(f'Successfully pushed new realtime data for {desk_id}')

async def on_periodic_desk_fetch(app: FastAPI, desk_id: str):
    logger.info(f'Periodic timer fetch processing for {desk_id}')

    # Service interruption here will break refreshing timer behaviour.
    # If that happens, send "desk_data_ingestion_init_desk" Kafka event to init timers again.
    col = app.db.last_desk_api_fetch

    logger.debug(f'on_periodic_desk_fetch setting new timer for {desk_id}')
    fetch_timestamp = datetime.now(timezone.utc) + timedelta(seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S)
    res = await app.http_client.post(f'{app.backend_hostname}/timer/', json={
        'trigger_timestamp': str(fetch_timestamp)
    })
    assert res.status_code == 201
    timer_id = res.json()

    update_result = col.update_one(
        {'_id': desk_id},
        {'$set': {
            'next_periodic_desk_fetch_timer_id': timer_id
        }}
    )
    if update_result.modified_count == 0:
        logger.warning(f'Failed to update periodic timer for {desk_id}')
    else:
        logger.debug(f'Updated periodic timer for {desk_id}')

    desk_rest_id = get_desk_rest_id(app, desk_id)
    res = await app.http_client.get(f'{app.desk_rest_api_url}/{app.desk_rest_api_key}/desks/{desk_rest_id}')
    assert res.status_code == 200
    logger.debug(f'periodic timer fetch: {res}')
    data = res.json()

    # TODO: use lastErrors to send to desk issue service
    periodic_desk_api_data = PeriodicDeskAPIData(
        _id=str(uuid.uuid4()),
        desk_id=desk_id,
        timestamp=datetime.now(),
        device_name=data['config']['name'],
        manufacturer=data['config']['manufacturer'],
        status=data['state']['status'],
        is_position_lost=data['state']['isPositionLost'],
        is_overload_protection_up=data['state']['isOverloadProtectionUp'],
        is_overload_protection_down=data['state']['isOverloadProtectionDown'],
        is_anti_collision=data['state']['isAntiCollision'],
    )
    col = app.db.periodic_desk_api_data
    try:
        periodic_desk_api_data = jsonable_encoder(periodic_desk_api_data)
        col.insert_one(periodic_desk_api_data)
    except DuplicateKeyError:
        logger.warning(f'Duplicate ID encountered while inserting periodic desk data {desk_id}')
        return
    logger.info(f'Successfully pushed new periodic data for {desk_id}')
    