import logging
import asyncio

from fastapi import FastAPI
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError

logger = logging.getLogger(__name__)


async def kafka_consumer_add(app: FastAPI, consumer: AIOKafkaConsumer, processor_fn):
    while True:
        try:
            await consumer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f'connection error, retrying: {e}')
            await asyncio.sleep(1)
    
    task = asyncio.create_task(processor_fn(app, consumer))
    if not hasattr(app, "kafka_consumers"):
        app.kafka_consumers = []
    
    app.kafka_consumers.append((consumer, task))

async def kafka_consumer_stop_all(app: FastAPI):
    for kafka_consumer in app.kafka_consumers:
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
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000
    )

    while True:
        try:
            await app.producer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f'connection error, retrying: {e}')
            await asyncio.sleep(1)

async def kafka_producer_stop(app: FastAPI):
    await app.producer.stop()
    app.producer = None

async def kafka_timer_producer_start(app: FastAPI):
    app.timer_producer = AIOKafkaProducer(
        bootstrap_servers='kafka:9092',
        partitioner=timer_partitioner,
        retry_backoff_ms=1000
    )

    while True:
        try:
            await app.timer_producer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f'connection error, retrying: {e}')
            await asyncio.sleep(1)

def timer_partitioner(key_bytes, all_partitions, available_partitions):
    key_partition = int.from_bytes(key_bytes)
    logger.info(f'timer_partitioner: {key_bytes} ({key_partition}), {all_partitions}, {available_partitions}')
    return all_partitions[key_partition]

async def kafka_timer_producer_stop(app: FastAPI):
    await app.timer_producer.stop()
    app.timer_producer = None