from contextlib import asynccontextmanager
from typing import Annotated
import logging
from uuid import UUID
import asyncio
import os

from fastapi import APIRouter, Body, Request, Response, Depends, FastAPI, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from aiokafka.errors import KafkaConnectionError
import pymongo

from .connection_manager import ConnectionManager, WebsocketEntity
from pydantic import BaseModel, Field
from .dependencies import get_current_user_ws

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

producer = None
consumer = None

async def cancel_and_wait(task):
    task.cancel()
    try:
        return await task
    except asyncio.CancelledError:
        pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    global producer, consumer
    logger.info('lifespan starting')
    
    producer = AIOKafkaProducer(bootstrap_servers='kafka:9092', retry_backoff_ms=1000)  
    consumer = AIOKafkaConsumer(
        'websocket_connection_send',
        bootstrap_servers='kafka:9092',
        retry_backoff_ms=1000)
    
    while True:
        try:
            await producer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f'connection error, retrying: {e}')
            await asyncio.sleep(1)
    
    while True:
        try:
            await consumer.start()
            break
        except KafkaConnectionError as e:
            logger.warning(f'connection error, retrying: {e}')
            await asyncio.sleep(1)
    
    app.mongo_client = pymongo.MongoClient(os.environ["MONGODB_URL"])
    db_name = os.environ["DBNAME"]
    app.db = app.mongo_client[db_name]
    app.connection_manager = ConnectionManager()
    
    task = asyncio.create_task(process_server_messages())

    logger.info('lifespan ready')

    yield

    logger.info('lifespan closing')

    await cancel_and_wait(task)
    await producer.stop()
    await consumer.stop()
    producer = None
    consumer = None
    app.mongo_client.close()
    app.mongo_client = None
    app.db = None
    app.connection_manager = None

    logger.info('lifespan closed')

async def process_server_messages():
    async for msg in consumer:
        logger.info(f'server msg: {msg}')
        
        connection_id = UUID(bytes=msg.key)
        value = msg.value.decode('utf-8')
        logger.info(f'connection_id={connection_id} value={value}')

        await connection_manager.send_text(connection_id, value)

router = APIRouter(
    # dependencies=[Depends(get_current_user)],
    responses={404: {"description": "Not found"}},
)

@router.get("/{id}", response_model=WebsocketEntity)
async def get_websocket(id: str, request: Request):
    connection_manager = request.app.connection_manager
    db = request.app.db
    return await connection_manager.get_connection(db, id)

@router.delete("/{id}")
async def delete_connection(id: str, request: Request, response: Response):
    connection_manager = request.app.connection_manager
    await connection_manager.remove_connection(request.app.db, id)

    key = id.bytes
    value = id.bytes
    await producer.send('websocket_connection_removed', key=key, value=value)

    response.status_code = status.HTTP_204_NO_CONTENT
    return response

@router.post("/multicast/{user_id}")
async def send_multicast_websocket(user_id: str, request: Request, response: Response, msg: str = Body(...)):
    connection_manager = request.app.connection_manager
    await connection_manager.send_multicast_text(request.app.db, user_id, msg)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response

@router.post("/{id}")
async def send_websocket(id: str, request: Request, response: Response, msg: str = Body(...)):
    connection_manager = request.app.connection_manager
    await connection_manager.send_text(id, msg)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response

ws_app = FastAPI(lifespan=lifespan)
ws_app.include_router(router)
ws_app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# TODO: fix auth cuz with websockets, even FastAPI docs examples do not work
@ws_app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    # current_user = Depends(get_current_user_ws)
):
    connection_manager = websocket.app.connection_manager
    db = websocket.app.db
    # user_id = str(current_user["_id"])
    user_id = "123123"
    logger.info(f'conn {user_id}')

    await websocket.accept()

    connection_id = await connection_manager.add_connection(db, websocket, user_id)

    key = connection_id.encode('utf-8')
    value = connection_id.encode('utf-8')
    await producer.send('websocket_connection_added', key=key, value=value)

    try:
        while True:
            text = await websocket.receive_text()

            key = connection_id.encode('utf-8')
            data = text.encode('utf-8')
            logger.info(f'send message {key} {data}')
            await producer.send('websocket_message_received', key=key, value=data)
    except WebSocketDisconnect:
        await connection_manager.remove_connection(db, connection_id)

        key = connection_id.encode('utf-8')
        value = connection_id.encode('utf-8')
        await producer.send('websocket_connection_removed', key=key, value=value)
        logger.info(f'remove connection completed {key}')
    logger.info(f'connection complete {key}')
    