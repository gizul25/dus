import logging
import asyncio
from datetime import datetime
import uuid

from fastapi import APIRouter, Body, Request, Response, Depends, FastAPI, status, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError
from ..kafka import kafka_consumer_add

from .timer_instance import TimerInstance

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/timer",
    # dependencies=[Depends(get_service)],
    responses={404: {"description": "Not found"}},
)

# (out of date) REST requests are distributed in unspecified manner by the load balancer, and IDs are meant for specific timer service instances. So, send any requests to Kafka where specific timer services can pick them up. Ideally, services would send their timer requests to Kafka, but REST APIs are provided for convenience.
# Issue: If Kafka partitioning mismatches partitioning in timer instance itself.

class Timer(BaseModel):
    id: str = Field(default_factory=uuid.uuid4, alias="_id")
    trigger_timestamp: datetime = Field(...)

class TimerCreate(BaseModel):
    trigger_timestamp: datetime = Field(...)

# TODO: loading timer_instance on restart
async def lifespan_start(app: FastAPI):
    consumer = AIOKafkaConsumer(
        'timer_create', 'timer_delete',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    
    # TODO: potential async issues
    app.timer_instance = TimerInstance(lambda id: on_timer_triggered(app, id))
    kafka_consumer_add(app, consumer, process_kafka_messages)

async def lifespan_stop(app: FastAPI):
    app.timer_instance = None

async def process_kafka_messages():
    async for msg in consumer:
        logger.info(f'kafka msg: {msg}')

async def on_timer_triggered(app: FastAPI, id):
    col = app.db.timers
    timer = col.find_one({"_id": id})
    if timer is None:
        logger.warn(f"Timer '{id}' triggered but timer does not exist in database anymore")
        return
    
    producer = app.producer
    key = id.encode('utf-8')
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
    timer = Timer(trigger_timestamp=timer_create.trigger_timestamp)
    timer = jsonable_encoder(timer)
    new_timer = col.insert_one(timer)
    timer_id = new_timer.inserted_id

    producer = request.app.producer
    key = timer_id.encode('utf-8')
    value = timer.trigger_timestamp.encode('utf-8')
    await producer.send('timer_create', key=key, value=value)

    return timer_id

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_timer(id: str, request: Request):
    col = request.app.db.timers
    delete_result = col.delete_one({"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Timer with ID {id} not found")
    
    producer = request.app.producer
    key = id.encode('utf-8')
    value = id.encode('utf-8')
    await producer.send('timer_delete', key=key, value=value)
