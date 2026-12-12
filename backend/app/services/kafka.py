import asyncio
import json
import logging
import traceback

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from fastapi import FastAPI

from .task_handler import TaskHandler

logger = logging.getLogger(__name__)


async def kafka_consumer_add(app: FastAPI, consumer: AIOKafkaConsumer, on_kafka_event):
    if app.lifespan_ready_event.is_set():
        await kafka_consumer_init(app, consumer, on_kafka_event)
        return

    if not hasattr(app, "kafka_pending_consumers"):
        app.kafka_pending_consumers = {}

    logger.info(f"appended pending consumer {consumer}")
    app.kafka_pending_consumers[consumer] = on_kafka_event


async def kafka_consumer_init(app: FastAPI, consumer: AIOKafkaConsumer, on_kafka_event):
    while True:
        try:
            logger.info(f"starting consumer {consumer}")
            await consumer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f"connection error, retrying: {e}")
            await asyncio.sleep(1)

    task = asyncio.create_task(process_kafka_messages(app, consumer, on_kafka_event))

    if not hasattr(app, "kafka_consumers"):
        app.kafka_consumers = []

    logger.info(f"initialized consumer {consumer}")
    app.kafka_consumers.append((consumer, task))

    if hasattr(app, "kafka_pending_consumers"):
        del app.kafka_pending_consumers[consumer]


async def process_kafka_messages(
    app: FastAPI, consumer: AIOKafkaConsumer, on_kafka_event
):
    await app.lifespan_ready_event.wait()

    task_handler = TaskHandler()
    
    async for msg in consumer:
        try:
            logger.info(f"on_kafka_event: {msg.topic}, {msg.key}, {msg.value}")
            await on_kafka_event(app, task_handler, msg.topic, msg.key, msg.value)
        except Exception as e:
            logger.error(f"Exception while processing event {msg}: {e}")
            traceback.print_exception(e)


# TODO: set async thread count
async def kafka_consumer_init_all(app: FastAPI):
    if not hasattr(app, "kafka_pending_consumers"):
        logger.info("no customers to init")
        return

    logger.info("initializing all customers")
    tasks = []
    for customer in app.kafka_pending_consumers:
        on_kafka_event = app.kafka_pending_consumers[customer]
        tasks.append(kafka_consumer_init(app, customer, on_kafka_event))

    await asyncio.gather(*tasks)
    logger.info("all customers initialized")


async def kafka_consumer_stop_all(app: FastAPI):
    if hasattr(app, "kafka_pending_consumers"):
        app.kafka_pending_consumers = None

    if not hasattr(app, "kafka_consumers"):
        logger.info("no customers to stop")
        return

    for kafka_consumer in app.kafka_consumers:
        logger.info(f"stopping consumer {kafka_consumer}")
        consumer, task = kafka_consumer

        await cancel_and_wait(task)
        await consumer.stop()
    app.kafka_consumers = None


async def cancel_and_wait(task):
    task.cancel()
    try:
        return await task
    except asyncio.CancelledError:
        pass


async def kafka_producer_start(app: FastAPI):
    app.producer = AIOKafkaProducer(
        bootstrap_servers="kafka:9092", retry_backoff_ms=1000
    )

    while True:
        try:
            logger.info(f"start producer {app.producer}")
            await app.producer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f"connection error, retrying: {e}")
            await asyncio.sleep(1)
    logger.info(f"producer successfully started {app.producer}")


async def kafka_producer_stop(app: FastAPI):
    logger.info(f"stop producer {app.producer}")
    await app.producer.stop()
    app.producer = None


async def kafka_timer_producer_start(app: FastAPI):
    app.timer_producer = AIOKafkaProducer(
        bootstrap_servers="kafka:9092",
        partitioner=timer_partitioner,
        retry_backoff_ms=1000,
    )

    while True:
        try:
            logger.info(f"start timer producer {app.timer_producer}")
            await app.timer_producer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f"connection error, retrying: {e}")
            await asyncio.sleep(1)
    logger.info(f"started timer producer successfully {app.timer_producer}")


def timer_partitioner(key_bytes, all_partitions, available_partitions):
    key_partition = int.from_bytes(key_bytes)
    logger.info(
        f"timer_partitioner: {key_bytes} ({key_partition}), {all_partitions}, {available_partitions}"
    )
    return all_partitions[key_partition]


async def kafka_timer_producer_stop(app: FastAPI):
    logger.info(f"stop timer producer {app.timer_producer}")
    await app.timer_producer.stop()
    app.timer_producer = None


async def kafka_send_event(app: FastAPI, topic: str, key: str, value: str | dict):
    key = key.encode("utf-8")
    if isinstance(value, dict):
        value = json.dumps(value).encode("utf-8")
    else:
        value = value.encode("utf-8")

    await app.producer.send(topic, key=key, value=value)
