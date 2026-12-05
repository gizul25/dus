import logging
import asyncio
from datetime import datetime
import os
import json
import uuid

from fastapi import APIRouter, Body, Request, Response, Depends, FastAPI, status, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError
from ..kafka import kafka_consumer_add
from dateutil.parser import parse as datetime_parse

from .timer_instance import TimerInstance

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/timer",
    tags=["timer"],
    # dependencies=[Depends(get_service)],
    responses={404: {"description": "Not found"}},
)

# Load balancer can send requests to any REST API server. But we want one timer service to handle all timers for a specific ID hash. So instead we split request processing into REST API, which can be handled by any server, and Kafka side where we reroute requests based on IDs.
# This has a slight issue that inspecting state of internal timer service, which has async tasks is complicated for each instance.

class Timer(BaseModel):
    id: str = Field(alias="_id")
    trigger_timestamp: datetime = Field(...)

class TimerCreate(BaseModel):
    trigger_timestamp: datetime = Field(...)

# TODO: loading timer_instance on restart
async def lifespan_start(app: FastAPI):
    consumer = AIOKafkaConsumer(
        'timer_create', 'timer_delete',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    
    app.instance_id = int(os.environ['INSTANCE_ID'])
    app.instance_count = int(os.environ['INSTANCE_COUNT'])
    
    app.timer_instance = TimerInstance(lambda id: on_timer_triggered(app, id))
    load_timers(app)
    await kafka_consumer_add(app, consumer, process_kafka_messages)

def load_timers(app: FastAPI):
    col = app.db.timers
    instance_timers = [timer for timer in col.find() if hash_is_this_instance(app, timer['_id'])]
    logger.info(f'instance_timers: {instance_timers}')
    for timer in instance_timers:
        timer['trigger_timestamp'] = datetime_parse(timer['trigger_timestamp'])
        app.timer_instance.timer_create(timer['_id'], timer['trigger_timestamp'])

def hash_get_instance(app: FastAPI, id: str):
    res = id.__hash__() % app.instance_count
    logger.info(f'hash_get_instance: {app} {id} = {res}')
    return res
    
def hash_is_this_instance(app: FastAPI, id: str):
    return hash_get_instance(app, id) == app.instance_id

async def lifespan_stop(app: FastAPI):
    await app.timer_instance.cleanup()
    app.timer_instance = None

async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    async for msg in consumer:
        logger.info(f'kafka msg: {msg}')
        logger.info(f'kafka topic: {msg.topic}')
        match msg.topic:
            case 'timer_create':
                obj = json.loads(msg.value.decode('utf-8'))
                obj['trigger_timestamp'] = datetime_parse(obj['trigger_timestamp'])
                logger.info(f'timer_create: {obj}')
                app.timer_instance.timer_create(obj['_id'], obj['trigger_timestamp'])
            case 'timer_delete':
                id = msg.value.decode('utf-8')
                logger.info(f'timer_delete: {id}')
                app.timer_instance.timer_delete(obj['_id'])

async def on_timer_triggered(app: FastAPI, id):
    logger.info(f'on_timer_triggered {id}')
    col = app.db.timers
    timer = col.find_one({"_id": id})
    if timer is None:
        logger.warn(f"Timer '{id}' triggered but timer does not exist in database anymore")
        return
    
    producer = app.producer
    key = bytes(hash_get_instance(app, id))
    value = id.encode('utf-8')
    await producer.send('timer_triggered', key=key, value=value)

    col.delete_one({"_id": id})

@router.get("/{id}", response_model=Timer)
async def get_timer(id: str, request: Request):
    col = request.app.db.timers
    timer = col.find_one({"_id": id})
    
    if timer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Timer with ID {id} not found")
    return timer

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=str)
async def create_timer(request: Request, timer_create: TimerCreate = Body(...)):
    col = request.app.db.timers
    timer = Timer(
        _id=str(uuid.uuid4()),
        trigger_timestamp=timer_create.trigger_timestamp
    )
    timer_json = jsonable_encoder(timer)
    logger.info(f'timer: {timer}')
    new_timer = col.insert_one(timer_json)
    timer_id = new_timer.inserted_id

    producer = request.app.producer
    key = bytes(hash_get_instance(request.app, timer_id))
    logger.info(f'timer again: {timer}')
    value = json.dumps(jsonable_encoder(timer)).encode('utf-8')
    await producer.send('timer_create', key=key, value=value)

    return timer_id

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_timer(id: str, request: Request):
    col = request.app.db.timers
    delete_result = col.delete_one({"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Timer with ID {id} not found")
    
    producer = request.app.producer
    key = bytes(hash_get_instance(request.app, id))
    value = id.encode('utf-8')
    await producer.send('timer_delete', key=key, value=value)
