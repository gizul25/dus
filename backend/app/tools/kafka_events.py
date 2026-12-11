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

    desk_id = "1-2-3-4"

    key = desk_id.encode('utf-8')
    data = desk_id.encode('utf-8')
    print(f'sending no wait {key} {data}')
    await producer.send("desk_data_ingestion_init_desk", key=key, value=data)

    print(f'stopping')
    await producer.stop()

asyncio.run(run())