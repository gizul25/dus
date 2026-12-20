import asyncio
import sys

from aiokafka import AIOKafkaProducer


async def run():
    producer = AIOKafkaProducer(bootstrap_servers="kafka:9092", retry_backoff_ms=1000)
    await producer.start()

    user_id = sys.argv[1]
    print(f"setting event to setup user {user_id}")

    key = user_id.encode("utf-8")
    data = user_id.encode("utf-8")
    await producer.send("user_created", key=key, value=data)
    await producer.stop()


asyncio.run(run())
