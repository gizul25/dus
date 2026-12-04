from contextlib import asynccontextmanager
import os
from asgi_lifespan import LifespanManager
import pytest
import logging
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pymongo import AsyncMongoClient
import pymongo

from app import make_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

@pytest.fixture()
async def app():
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info('lifespan starting')

        app.mongo_client = pymongo.MongoClient(os.environ.get(
            "MONGODB_URL",
            "mongodb://root:password@localhost:27017/?authSource=admin"))
        db_name = "testdb"
        app.mongo_client.drop_database(db_name)
        app.db = app.mongo_client[db_name]

        logger.info('lifespan ready')

        yield

        logger.info('lifespan closing')

        app.mongo_client.close()
        app.mongo_client = None
        app.db = None

        logger.info('lifespan closed')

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
