import asyncio
import logging
import os
from contextlib import asynccontextmanager

import httpx
import pymongo
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import (
    DeskAPI,
    DeskDataIngestionAPI,
    DeskProfileAPI,
    DeskSessionAPI,
    HealthReminderAPI,
    TimerAPI,
    WebsocketAPI,
)
from .desk_reminder import reminder
from .routers import auth, desk, telemetry, user
from .routers.admin import users as admin_users
from .services import desk as service_desk, maper as service_map
from .services import (
    desk_data_ingestion,
    desk_issue,
    desk_profile,
    desk_session,
    health_reminder,
    infoboard,
    kafka,
    timer,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("lifespan starting")

    app.lifespan_ready_event = asyncio.Event()
    # TODO: adjust timeout after testing error handling
    app.mongo_client = pymongo.MongoClient(
        os.environ["MONGODB_URL"], connect=True, timeoutMS=3000
    )
    app.mongo_async_client = pymongo.AsyncMongoClient(
        os.environ["MONGODB_URL"], connect=True, timeoutMS=3000
    )
    db_name = os.environ["DBNAME"]
    app.db = app.mongo_client[db_name]
    app.db_async = app.mongo_async_client[db_name]
    app.db["users"].create_index("email", unique=True)

    app.desk_rest_api_url = os.environ["DESK_REST_API_URL"]
    app.desk_rest_api_key = os.environ["DESK_REST_API_KEY"]
    app.backend_hostname = os.environ["BACKEND_HOSTNAME"]
    app.ws_hostname = "http://ws:7000"
    app.http_client = httpx.AsyncClient(timeout=3)

    app.health_reminder_api = HealthReminderAPI(app.backend_hostname, app.http_client)
    app.desk_api = DeskAPI(app.backend_hostname, app.http_client)
    app.desk_profile_api = DeskProfileAPI(app.backend_hostname, app.http_client)
    app.desk_data_ingestion_api = DeskDataIngestionAPI(
        app.backend_hostname, app.http_client
    )
    app.timer_api = TimerAPI(app.backend_hostname, app.http_client)
    app.desk_session_api = DeskSessionAPI(app.backend_hostname, app.http_client)
    app.websocket_api = WebsocketAPI(app.ws_hostname, app.http_client)

    await kafka.kafka_producer_start(app)
    await timer.lifespan_start(app)
    await desk_data_ingestion.lifespan_start(app)
    await service_desk.lifespan_start(app)
    await desk_session.lifespan_start(app)
    await service_map.lifespan_start(app)
    await desk_issue.lifespan_start(app)
    await health_reminder.lifespan_start(app)

    await kafka.kafka_consumer_init_all(app)

    app.lifespan_ready_event.set()

    logger.info("lifespan ready")

    yield

    logger.info("lifespan closing")

    await kafka.kafka_consumer_stop_all(app)
    await kafka.kafka_producer_stop(app)
    await desk_issue.lifespan_stop(app)
    await timer.lifespan_stop(app)
    await service_map.lifespan_stop(app)
    
    app.mongo_client.close()
    app.mongo_client = None
    await app.mongo_async_client.close()
    app.mongo_async_client = None
    app.http_client = None
    app.http_client_auth = None
    app.db = None

    logger.info("lifespan closed")


def make_app(lifespan):
    app = FastAPI(
        lifespan=lifespan,
    )

    app.include_router(desk_session.router)
    app.include_router(telemetry.router)
    app.include_router(user.router)
    app.include_router(desk.router)
    app.include_router(auth.router)
    app.include_router(admin_users.router)
    app.include_router(infoboard.router)
    app.include_router(timer.router)
    app.include_router(service_desk.router)
    app.include_router(desk_profile.router)
    app.include_router(desk_data_ingestion.router)
    app.include_router(service_map.router)
    
    app.include_router(desk_issue.router)
    app.include_router(health_reminder.router)

    app.include_router(reminder)

    @app.get("/")
    async def root():
        return {"message": "Hello from backend!"}

    return app


backend_app = make_app(lifespan)
backend_app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
