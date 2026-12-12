import asyncio
import logging
import os
from datetime import datetime

import httpx
from aiokafka import AIOKafkaConsumer
from fastapi import APIRouter, FastAPI, HTTPException, Request, status

from ..kafka import kafka_consumer_add, kafka_send_event
from .desk_data_ingestion import (
    DeskDataIngestion,
    DeskDataIngestionIntegration,
    RealtimeDeskAPIData,
    db_get_latest_realtime_desk_data,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/desk-data-ingestion",
    tags=["desk-data-ingestion"],
    responses={404: {"description": "Not found"}},
)


class InvalidAPIResponseException(Exception):
    def __init__(self, res, expected_status_code):
        super().__init__(
            f"Invalid API response. Expected {expected_status_code}, received {res.status_code}. URL: {res.url}. Response text: {res.text}"
        )


class DeskDataIngestionIntegrationReal(DeskDataIngestionIntegration):
    def __init__(self, app: FastAPI):
        self.app = app

    async def create_timer(self, timestamp: datetime):
        # TODO: sometimes returns 502 Bad Gateway by Nginx, not sure when
        logger.debug(f"url: {self.app.backend_hostname}/timer/")
        res = await self.app.http_client.post(
            f"{self.app.backend_hostname}/timer/",
            json={"trigger_timestamp": str(timestamp)},
        )
        if res.status_code != 201:
            raise InvalidAPIResponseException(res, 201)
        return res.json()

    async def get_desk_rest_id(self, desk_id: str):
        logger.debug(f"get_desk_rest_id, {desk_id}")
        res = await self.app.http_client.get(
            f"{self.app.backend_hostname}/desks/{desk_id}"
        )
        if res.status_code != 200:
            raise InvalidAPIResponseException(res, 200)
        desk = res.json()
        return desk["desk_rest_id"]

    async def get_desk_data(self, desk_rest_id: str):
        res = await self.app.http_client.get(
            f"{self.app.desk_rest_api_url}/{self.app.desk_rest_api_key}/desks/{desk_rest_id}"
        )
        if res.status_code != 200:
            raise InvalidAPIResponseException(res, 200)
        logger.debug(f"get_desk_data fetch: {res}")
        return res.json()

    async def send_event(self, topic: str, key: str, value: str):
        await kafka_send_event(self.app, topic, key, value)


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
        "timer_triggered",
        "desk_data_ingestion_trigger_init",
        "desk_created",
        "desk_updated",
        group_id="desk_data_ingestion",
        bootstrap_servers="kafka:9092",
        retry_backoff_ms=1000,
    )

    await kafka_consumer_add(app, consumer, process_kafka_messages)


async def lifespan_stop(app: FastAPI):
    app.http_client = None


async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    await app.lifespan_ready_event.wait()
    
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
                case "desk_data_ingestion_trigger_init":
                    desk_id = msg.key.decode("utf-8")
                    tg.create_task(app.desk_data_ingestion.init_desk(desk_id))
                case "desk_created":
                    desk_id = msg.key.decode("utf-8")
                    tg.create_task(app.desk_data_ingestion.init_desk(desk_id))
                case "desk_updated":
                    desk_id = msg.key.decode("utf-8")
                    tg.create_task(app.desk_data_ingestion.init_desk(desk_id))


@router.get("/{id}/realtime/latest", response_model=RealtimeDeskAPIData)
def get_latest_realtime_desk_data(id: str, request: Request):
    realtime_data = db_get_latest_realtime_desk_data(request.app.db, id)
    if realtime_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Data for desk ID {id} not found",
        )
    return realtime_data
