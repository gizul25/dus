import asyncio
import logging
import uuid
from asyncio import TaskGroup

from aiokafka import AIOKafkaConsumer
from fastapi import (
    APIRouter,
    Body,
    FastAPI,
    HTTPException,
    Query,
    Request,
    run_in_threadpool,
    status,
)
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.collection import Collection

from ..kafka import kafka_consumer_add, kafka_send_event
from .height_control import HeightControl, HeightControlInterface

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin/desks",
    tags=["admin"],
    # TODO: Reintroduce once supports server auth
    # dependencies=[Depends(get_current_admin)],
    responses={404: {"description": "Not found"}},
)


class Desk(BaseModel):
    id: str = Field(default_factory=uuid.uuid4, alias="_id")
    name: str = Field(...)
    desk_rest_id: str = Field(...)
    min_height_mm: int = Field(...)
    max_height_mm: int = Field(...)
    desk_category_id: str = Field(...)
    # TODO: update docs
    # None means no automatic height control
    desired_desk_height_mm: int | None = Field(...)
    current_desk_profile_id: str | None = Field(...)
    desired_desk_profile_id: str | None = Field(...)


class DeskCreate(BaseModel):
    name: str = Field(...)
    desk_rest_id: str = Field(...)
    min_height_mm: int = Field(...)
    max_height_mm: int = Field(...)
    desk_category_id: str = Field(...)


class DeskUpdate(BaseModel):
    name: str | None
    desk_rest_id: str | None
    min_height_mm: int | None
    max_height_mm: int | None
    desk_category_id: str | None
    desired_desk_height_mm: int | None
    current_desk_profile_id: str | None
    desired_desk_profile_id: str | None


class InvalidAPIResponseException(Exception):
    def __init__(self, res, expected_status_code):
        super().__init__(
            f"Invalid API response. Expected {expected_status_code}, received {res.status_code}"
        )


class UserNotFoundException(Exception):
    def __init__(self, user_id: str):
        super().__init__(f"User not found: {user_id}")


class HeightControlInterfaceReal(HeightControlInterface):
    def __init__(self, app: FastAPI):
        self.app = app

    async def set_desk_height(self, desk_id: str, desired_desk_height_mm: int):
        desk_rest_id = await run_in_threadpool(
            self.db.desks.find_one, {"_id": desk_id}, {"desk_rest_id": 1}
        )

        res = await self.app.http_client.put(
            f"{self.app.desk_rest_api_url}/{self.app.desk_rest_api_key}/desks/{desk_rest_id}/state",
            json={"position_mm": desired_desk_height_mm},
        )
        if res.status_code != 200:
            raise InvalidAPIResponseException(res, 200)
        logger.debug(f"set_desk_height put: {res}")

    async def send_event(self, topic: str, key: str, value: str):
        await kafka_send_event(self.app, topic, key, value)

    async def get_desk_profile_height(self, desk_profile_id: str) -> int:
        # TODO: replace mock once desk profile gets merged to main
        desk_profiles = {
            "dp1": 1100,
            "dp2": 900,
        }
        return desk_profiles[desk_profile_id]


async def lifespan_start(app: FastAPI):
    integration = HeightControlInterfaceReal(app)
    app.height_control = HeightControl(app.db, integration)
    app.ws_hostname = "http://ws:7000"
    consumer = AIOKafkaConsumer(
        "websocket_message_received",
        "desk_data_ingestion_height_changed",
        group_id="desk",
        bootstrap_servers="kafka:9092",
        retry_backoff_ms=1000,
    )

    await kafka_consumer_add(app, consumer, process_kafka_messages)


async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    async with asyncio.TaskGroup() as tg:
        async for msg in consumer:
            logger.debug(f"kafka msg: {msg}")
            await on_kafka_event(app, tg, msg.topic, msg.key, msg.value)


async def on_kafka_event(
    app: FastAPI, tg: TaskGroup, topic: str, key: bytes, value: bytes
):
    logger.info(f"on_kafka_event: {topic}, {key}, {value}")
    match topic:
        case "websocket_message_received":
            connection_id = key.decode("utf-8")
            text = value.decode("utf-8")
            manually_changed_desk_height = int(text)

            tg.create_task(
                on_manually_changed_desk_height(
                    app, connection_id, manually_changed_desk_height
                )
            )
        # TODO: not implemented on sender side
        case "desk_data_ingestion_height_changed":
            pass


async def on_manually_changed_desk_height(
    app: FastAPI, connection_id: str, manually_changed_desk_height: int
):
    logger.info(
        f"on_manually_changed_desk_height: {connection_id}, {manually_changed_desk_height}"
    )
    desk = await map_connection_to_desk(app, connection_id)

    await app.height_control.set_desk_desired_height(
        app, desk, manually_changed_desk_height
    )


async def map_connection_to_desk(app: FastAPI, connection_id: str) -> Desk:
    res = await app.http_client.get(f"{app.ws_hostname}/{connection_id}")
    if res.status_code != 200:
        raise InvalidAPIResponseException(res, 200)
    websocket_entity = res.json()
    user_id = websocket_entity["user_id"]

    # TODO: use user service once it's merged to main
    users = {
        "test-user": "desk1",
        "test-user2": "desk2",
    }
    if not user_id in users:
        raise UserNotFoundException(user_id)
    return users[user_id]


@router.get("/", response_model=list[Desk])
async def get_desks(
    request: Request,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
):
    col: Collection = request.app.db.desks
    desks = list(col.find(limit=limit, offset=offset))
    return desks


@router.get("/{id}", response_model=Desk)
def get_desk(id: str, request: Request):
    col = request.app.db.desks
    desk = col.find_one({"_id": id})
    if desk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Desk with ID {id} not found"
        )
    return desk


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=str)
async def create_desk(request: Request, desk_create: DeskCreate = Body(...)):
    col = request.app.db.desks

    desk = Desk(
        _id=str(uuid.uuid4()),
        name=desk_create.name,
        desk_rest_api_id=desk_create.desk_rest_api_id,
        min_height_mm=desk_create.min_height_mm,
        max_height_mm=desk_create.max_height_mm,
        desk_category_id=desk_create.desk_category_id,
        desired_desk_height_mm=None,
        current_desk_profile_id=None,
        desired_desk_profile_id=None,
    )

    desk = jsonable_encoder(desk)
    new_desk = await run_in_threadpool(col.insert_one, desk)

    id = new_desk.inserted_id
    await kafka_send_event(request.app, "desk_created", id, id)

    return id


@router.put("/{id}", response_model=Desk)
async def update_desk(id: str, request: Request, desk: DeskUpdate = Body(...)):
    if desk.desired_desk_height_mm is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot set desired desk height through update desk API endpoint. Use dedicated endpoint instead.",
        )
    if desk.desired_desk_profile_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot set desired desk profile through update desk API endpoint. Use dedicated endpoint instead.",
        )

    return await _update_desk(id, request, desk)


async def _update_desk(app: FastAPI, id: str, desk: DeskUpdate):
    desk = jsonable_encoder(desk)
    col = app.db.desks

    # Multiple consecutive DB queries and writes, might have rare race conditions
    old_desk = await run_in_threadpool(col.find_one, {"_id": id})
    update_result = await run_in_threadpool(col.update_one, {"_id": id}, {"$set": desk})

    if update_result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Desk with ID {id} not found"
        )

    existing_desk = await run_in_threadpool(col.find_one, {"_id": id})
    if existing_desk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Desk with ID {id} not found"
        )

    await kafka_send_event(
        app,
        "desk_updated",
        id,
        {"old_desk_data": old_desk, "new_desk_data": existing_desk},
    )

    return existing_desk


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_desk(id: str, request: Request):
    col = request.app.db.desks
    delete_result = await run_in_threadpool(col.delete_one, {"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Desk with ID {id} not found"
        )

    await kafka_send_event(request.app, "desk_deleted", id, id)


@router.put("/{id}/desired_desk_height", status_code=status.HTTP_204_NO_CONTENT)
async def set_desired_desk_height(
    id: str, request: Request, desired_desk_height_mm: int | None = Body(...)
):
    col = request.app.db.desks
    desk = col.find_one({"_id": id})
    if desk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Desk with ID {id} not found"
        )

    await request.app.height_control.set_desk_desired_height(
        desk, desired_desk_height_mm
    )


@router.put("/{id}/desired_desk_profile", status_code=status.HTTP_204_NO_CONTENT)
async def set_desired_desk_profile(
    id: str, request: Request, desired_desk_profile_id: int = Body(...)
):
    await request.app.height_control.set_desired_desk_profile(
        id, desired_desk_profile_id
    )
