import asyncio
import logging

from aiokafka import AIOKafkaConsumer, TopicPartition

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

async def run():
    consumer = AIOKafkaConsumer(
        # "timer_create", "timer_delete",
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000
    )

    # If aiokafka assigns itself to partition, which does not yet exist, it enters into metadata send/receive loop,
    # which burns a lot of CPU (~50-70%).
    consumer.assign([
        TopicPartition('timer_create', 1),
        TopicPartition('timer_delete', 1),
    ])

    logger.info(f'starting consumer {consumer}')
    await consumer.start()

    async def process_kafka_messages(consumer: AIOKafkaConsumer):
        async for msg in consumer:
            logger.info(f'kafka msg: {msg}')
            logger.info(f'kafka topic: {msg.topic}')
    
    await process_kafka_messages(consumer)

asyncio.run(run())