import asyncio
import json
import logging

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from fastapi import FastAPI

logger = logging.getLogger(__name__)


async def kafka_consumer_add(app: FastAPI, consumer: AIOKafkaConsumer, processor_fn):
    while True:
        try:
            logger.info(f"starting consumer {consumer}")
            await consumer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f"connection error, retrying: {e}")
            await asyncio.sleep(1)

    # TODO: pipe errors before it's closed
    task = asyncio.create_task(processor_fn(app, consumer))
    if not hasattr(app, "kafka_consumers"):
        app.kafka_consumers = []

    logger.info(f"appended consumer {consumer}")
    app.kafka_consumers.append((consumer, task))


async def kafka_consumer_stop_all(app: FastAPI):
    if not hasattr(app, "kafka_consumers"):
        logger.info(f"no customers to stop")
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


async def kafka_send_event(
    app: FastAPI, topic: str, key: str, value: str | dict
):
    key = key.encode("utf-8")
    if isinstance(value, dict):
        value = json.dumps(value).encode("utf-8")
    else:
        value = value.encode("utf-8")

    await app.producer.send(topic, key=key, value=value)
