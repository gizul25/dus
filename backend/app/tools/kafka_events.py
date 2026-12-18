import asyncio

from aiokafka import AIOKafkaProducer

async def run():
    print('run')
    producer = AIOKafkaProducer(
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000
    )
    print(f'producer {producer}')
    await producer.start()

    desk_id = "3f457c7f-5d52-4767-89a9-459ed8a8ef5f"

    key = desk_id.encode('utf-8')
    data = desk_id.encode('utf-8')
    print(f'sending no wait {key} {data}')
    await producer.send("desk_data_ingestion_trigger_init", key=key, value=data)

    print(f'stopping')
    await producer.stop()

asyncio.run(run())