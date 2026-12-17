import logging
import os
from contextlib import asynccontextmanager

import pymongo
import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app import make_app

from .services import kafka

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


@pytest.fixture()
async def app():
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("lifespan starting")

        app.mongo_client = pymongo.MongoClient(os.environ.get("MONGODB_URL"))
        app.mongo_async_client = pymongo.AsyncMongoClient(os.environ["MONGODB_URL"])
        db_name = "testdb"
        app.mongo_client.drop_database(db_name)
        await app.mongo_async_client.drop_database(db_name)
        app.db = app.mongo_client[db_name]
        app.db_async = app.mongo_async_client[db_name]
        await kafka.kafka_producer_start(app)

        logger.info("lifespan ready")

        yield

        logger.info("lifespan closing")

        await kafka.kafka_consumer_stop_all(app)
        await kafka.kafka_producer_stop(app)
        app.mongo_client.close()
        app.mongo_client = None
        await app.mongo_async_client.close()
        app.mongo_async_client = None
        app.db = None
        app.db_async = None

        logger.info("lifespan closed")

    app = make_app(lifespan)

    async with LifespanManager(app) as manager:
        logger.info("We're in!")
        yield manager.app


@pytest.fixture()
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://app.io"
    ) as client:
        logger.info("Client is ready")
        yield client
