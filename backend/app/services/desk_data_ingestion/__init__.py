import asyncio
import logging
import os
from datetime import datetime

import httpx
from aiokafka import AIOKafkaConsumer
from fastapi import FastAPI

from ..kafka import kafka_consumer_add
from .desk_data_ingestion import DeskDataIngestion, DeskDataIngestionIntegration

logger = logging.getLogger(__name__)

class DeskDataIngestionIntegrationReal(DeskDataIngestionIntegration):
    def __init__(self, app: FastAPI):
        self.app = app

    async def create_timer(self, timestamp: datetime):
        logger.debug(f'url: {self.app.backend_hostname}/timer/')
        res = await self.app.http_client.post(f'{self.app.backend_hostname}/timer/', json={
            'trigger_timestamp': str(timestamp)
        })
        assert res.status_code == 201
        return res.json()
    
    def get_desk_rest_id(self, desk_id: str):
        # TODO: replace mock with proper DeskService call
        desks = {
            '1-2-3-4': 'cd:fb:1a:53:fb:e6',
            '5-6-7-8': '70:9e:d5:e7:8c:98'
        }
        return desks[desk_id]
    
    async def get_desk_data(self, desk_rest_id: str):
        res = await self.app.http_client.get(f'{self.app.desk_rest_api_url}/{self.app.desk_rest_api_key}/desks/{desk_rest_id}')
        assert res.status_code == 200
        logger.debug(f'realtime timer fetch: {res}')
        return res.json()

# Other services are not initialized here, do not call them
async def lifespan_start(app: FastAPI):
    app.desk_rest_api_url = os.environ["DESK_REST_API_URL"]
    app.desk_rest_api_key = os.environ["DESK_REST_API_KEY"]
    app.backend_hostname = os.environ["BACKEND_HOSTNAME"]
    app.http_client = httpx.AsyncClient(timeout=3)
    app.db.last_desk_api_fetch.create_index(
        "next_realtime_desk_fetch_timer_id", unique=True
    )
    app.db.last_desk_api_fetch.create_index(
        "next_periodic_desk_fetch_timer_id", unique=True
    )

    integration = DeskDataIngestionIntegrationReal(app)
    app.desk_data_ingestion = DeskDataIngestion(app.db, integration)
    consumer = AIOKafkaConsumer(
        # TODO: on_desk_create/on_desk_update should trigger desk_data_ingestion_init_desk
        "timer_triggered",
        "desk_data_ingestion_init_desk",
        group_id="desk_data_ingestion",
        bootstrap_servers="kafka:9092",
        retry_backoff_ms=1000,
    )

    await kafka_consumer_add(app, consumer, process_kafka_messages)

async def lifespan_stop(app: FastAPI):
    app.http_client = None

async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    async with asyncio.TaskGroup() as tg:
        async for msg in consumer:
            logger.info(f"kafka msg: {msg}")
            logger.debug(f"kafka topic: {msg.topic}")
            match msg.topic:
                case "timer_triggered":
                    timer_id = msg.value.decode("utf-8")
                    ty, desk_id = app.desk_data_ingestion.get_timer_data(timer_id)

                    if ty == "realtime":
                        tg.create_task(
                            app.desk_data_ingestion.realtime_desk_fetch(desk_id)
                        )
                    if ty == "periodic":
                        tg.create_task(
                            app.desk_data_ingestion.periodic_desk_fetch(desk_id)
                        )
                case "desk_data_ingestion_init_desk":
                    desk_id = msg.value.decode("utf-8")
                    tg.create_task(app.desk_data_ingestion.init_desk(desk_id))
