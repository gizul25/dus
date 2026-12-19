import json
import logging
import os
import uuid
from datetime import datetime

from aiokafka import AIOKafkaConsumer, TopicPartition
from dateutil.parser import parse as datetime_parse
from fastapi import (
    APIRouter,
    Body,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status,
)
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

from ..kafka import (
    kafka_consumer_add,
    kafka_timer_producer_start,
    kafka_timer_producer_stop,
)
from ...dependencies import get_service
from ..task_handler import TaskHandler
from .timer_instance import TimerInstance

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/timer",
    tags=["timer"],
    dependencies=[Depends(get_service("timer_service"))],
    responses={404: {"description": "Not found"}},
)

# Load balancer can send requests to any REST API server. But we want one timer service to handle all timers for a specific ID hash. So instead we split request processing into REST API, which can be handled by any server, and Kafka side where we reroute requests based on IDs.
# This has a slight issue that inspecting state of internal timer service, which has async tasks is complicated for each instance.


class Timer(BaseModel):
    id: str = Field(alias="_id")
    trigger_timestamp: datetime = Field(...)


class TimerCreate(BaseModel):
    trigger_timestamp: datetime = Field(...)


async def lifespan_start(app: FastAPI):
    app.instance_id = int(os.environ["INSTANCE_ID"])
    app.instance_count = int(os.environ["INSTANCE_COUNT"])

    await kafka_timer_producer_start(app)

    consumer = AIOKafkaConsumer(bootstrap_servers="kafka:9092", retry_backoff_ms=1000)
    logger.info(f"assigning Kafka partitions for instance_id {app.instance_id}")
    consumer.assign(
        [
            TopicPartition("timer_create", app.instance_id),
            TopicPartition("timer_delete", app.instance_id),
        ]
    )

    app.timer_instance = TimerInstance(lambda id: on_timer_triggered(app, id))
    # a bit long-running but should be fine
    await load_timers(app)
    await kafka_consumer_add(app, consumer, on_kafka_event)


async def load_timers(app: FastAPI):
    logger.info("loading timers started")
    col = app.db_async.timers

    timers = await col.find().to_list()
    instance_timers = [
        timer for timer in timers if hash_is_this_instance(app, timer["_id"])
    ]
    logger.info(f"instance_timers: (length: {len(instance_timers)}) {instance_timers}")

    # TODO: handling lifespan stop
    app.init_timer_task_handler = TaskHandler()

    for timer in instance_timers:
        timer["trigger_timestamp"] = datetime_parse(timer["trigger_timestamp"])
        app.timer_instance.timer_create(app.init_timer_task_handler, timer["_id"], timer["trigger_timestamp"])
    logger.info("loading timers finished")


def hash_get_instance(app: FastAPI, tid: str):
    # https://docs.python.org/3/reference/datamodel.html#object.__hash__
    # Randomness of hashing and PYTHONHASHSEED env variable
    hashed_id = hash(tid)
    res = hashed_id % app.instance_count
    logger.info(f"hash_get_instance: {app.instance_count} {hashed_id} {tid} = {res}")
    return res


def hash_is_this_instance(app: FastAPI, tid: str):
    return hash_get_instance(app, tid) == app.instance_id


async def lifespan_stop(app: FastAPI):
    await kafka_timer_producer_stop(app)
    await app.timer_instance.cleanup()
    app.timer_instance = None


async def on_kafka_event(
    app: FastAPI, task_handler: TaskHandler, topic: str, key: bytes, value: bytes
):
    match topic:
        case "timer_create":
            obj = json.loads(value.decode("utf-8"))
            obj["trigger_timestamp"] = datetime_parse(obj["trigger_timestamp"])
            logger.info(f"timer_create: {obj}")

            app.timer_instance.timer_create(task_handler, obj["_id"], obj["trigger_timestamp"])
        case "timer_delete":
            id = value.decode("utf-8")
            logger.info(f"timer_delete: {id}")

            app.timer_instance.timer_delete(id)


async def on_timer_triggered(app: FastAPI, id):
    logger.info(f"on_timer_triggered {id}")
    col = app.db_async.timers
    delete_result = await col.delete_one({"_id": id})
    logger.info(f"on_timer_triggered delete_result {delete_result}")
    if delete_result.deleted_count == 0:
        logger.warning(
            f"Timer '{id}' triggered but timer does not exist in database anymore"
        )
        return

    # This uses standard producer, because it doesn't need special partition handling
    producer = app.producer
    key = id.encode("utf-8")
    value = id.encode("utf-8")
    await producer.send("timer_triggered", key=key, value=value)


@router.get("/{id}", response_model=Timer)
async def get_timer(id: str, request: Request):
    col = request.app.db_async.timers
    timer = await col.find_one({"_id": id})

    if timer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timer with ID {id} not found",
        )
    return timer


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=str)
async def create_timer(request: Request, timer_create: TimerCreate = Body(...)):
    col = request.app.db_async.timers
    timer = Timer(
        _id=str(uuid.uuid4()), trigger_timestamp=timer_create.trigger_timestamp
    )
    timer_json = jsonable_encoder(timer)
    logger.info(f"timer: {timer}")
    new_timer = await col.insert_one(timer_json)
    timer_id = new_timer.inserted_id

    timer_producer = request.app.timer_producer
    key = hash_get_instance(request.app, timer_id).to_bytes()
    logger.info(f"timer again: {timer}")
    value = json.dumps(jsonable_encoder(timer)).encode("utf-8")
    await timer_producer.send("timer_create", key=key, value=value)

    return timer_id


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_timer(id: str, request: Request):
    col = request.app.db_async.timers
    delete_result = await col.delete_one({"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Timer with ID {id} not found",
        )

    timer_producer = request.app.timer_producer
    key = hash_get_instance(request.app, id).to_bytes()
    value = id.encode("utf-8")
    await timer_producer.send("timer_delete", key=key, value=value)
