import logging
import os
from contextlib import asynccontextmanager

import pymongo
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .desk_reminder import reminder
from .routers import auth, desk, infoboard, telemetry, user
from .routers.admin import users as admin_users
from .services import desk as service_desk
from .services import desk_data_ingestion, desk_profile, desk_session, kafka, timer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("lifespan starting")

    app.mongo_client = pymongo.MongoClient(os.environ["MONGODB_URL"])
    db_name = os.environ["DBNAME"]
    app.db = app.mongo_client[db_name]
    app.db["users"].create_index("email", unique=True)

    app.db["desk_sessions"].create_index([("user_id", 1), ("started_at", -1)])
    app.db["desk_sessions"].create_index([("desk_id", 1), ("finished_at", 1)])
    app.db["desk_sessions"].create_index(
        [("user_id", 1)],
        unique=True,
        partialFilterExpression={"finished_at": None},
        name="one_open_session_per_user",
    )
    await kafka.kafka_producer_start(app)
    await timer.lifespan_start(app)
    await desk_data_ingestion.lifespan_start(app)
    await service_desk.lifespan_start(app)

    logger.info("lifespan ready")

    yield

    logger.info("lifespan closing")

    await kafka.kafka_consumer_stop_all(app)
    await kafka.kafka_producer_stop(app)
    await timer.lifespan_stop(app)
    await desk_data_ingestion.lifespan_stop(app)
    app.mongo_client.close()
    app.mongo_client = None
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
    allow_headers=["*"]
)