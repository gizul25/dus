import asyncio
import json
import logging
from asyncio import TaskGroup

from aiokafka import AIOKafkaConsumer
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool

from ...dependencies import get_current_admin, get_current_user
from ..kafka import kafka_consumer_add

# TODO: Needed for infoboard. Fix modularity
from . import desk_sessions
from .desk_sessions import (
    CheckInRequest,
    DeskSession,
    SessionConflict,
    SessionFinished,
    StatusUpdateRequest,
    end_session,
    get_open_session_for_desk,
    get_open_session_for_user,
    get_open_sessions_for_desk,
    set_status,
    start_session,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/desk-sessions", tags=["desk-sessions"])

# TODO: consider putting sync db calls to threadpool


class InvalidAPIResponseException(Exception):
    def __init__(self, res, expected_status_code):
        super().__init__(
            f"Invalid API response. Expected {expected_status_code}, received {res.status_code}. URL: {res.url}. Response text: {res.text}"
        )


async def lifespan_start(app: FastAPI):
    app.db["desk_sessions"].create_index([("user_id", 1), ("started_at", -1)])
    app.db["desk_sessions"].create_index([("desk_id", 1), ("finished_at", 1)])
    app.db["desk_sessions"].create_index(
        [("user_id", 1)],
        unique=True,
        partialFilterExpression={"finished_at": None},
        name="one_open_session_per_user",
    )

    consumer = AIOKafkaConsumer(
        "desk_data_ingestion_realtime_desk_fetch",
        group_id="desk_session",
        bootstrap_servers="kafka:9092",
        retry_backoff_ms=1000,
    )
    await kafka_consumer_add(app, consumer, process_kafka_messages)


async def process_kafka_messages(app: FastAPI, consumer: AIOKafkaConsumer):
    await app.lifespan_ready_event.wait()

    async with asyncio.TaskGroup() as tg:
        async for msg in consumer:
            logger.debug(f"kafka msg: {msg}")
            await on_kafka_event(app, tg, msg.topic, msg.key, msg.value)


async def on_kafka_event(
    app: FastAPI, tg: TaskGroup, topic: str, key: bytes, value: bytes
):
    logger.info(f"on_kafka_event: {topic}, {key}, {value}")
    match topic:
        case "desk_data_ingestion_realtime_desk_fetch":
            desk_id = key.decode("utf-8")
            realtime_data = json.loads(value.decode("utf-8"))

            new_desk_height_mm = int(realtime_data["desk_height_mm"])

            tg.create_task(on_desk_height_changed(app, desk_id, new_desk_height_mm))


async def on_desk_height_changed(app: FastAPI, desk_id: str, new_desk_height_mm: int):
    logger.info(f"on_desk_height_changed: {desk_id}, {new_desk_height_mm}")

    desk_session = await run_in_threadpool(get_open_session_for_desk, app.db, desk_id)
    if desk_session is None:
        return

    user_id = desk_session["user_id"]
    await send_multicast_message(
        app,
        user_id,
        {"ty": "desk_height_changed", "new_desk_height_mm": new_desk_height_mm},
    )


async def send_multicast_message(app: FastAPI, user_id: str, msg: dict):
    msg = json.dumps(msg)

    res = await app.http_client.post(
        f"{app.ws_hostname}/multicast/{user_id}",
        data=msg,
    )
    if res.status_code != 204:
        raise InvalidAPIResponseException(res, 204)
    logger.debug(f"send_multicast_message completed: {user_id}, {msg}")


@router.get(
    "/", response_model=list[DeskSession], dependencies=[Depends(get_current_admin)]
)
def list_sessions(request: Request, offset: int = 0, limit: int = 100):
    limit = max(1, min(limit, 500))
    return list(
        request.app.db.desk_sessions.find()
        .sort("started_at", -1)
        .skip(max(0, offset))
        .limit(limit)
    )


@router.get("/user/{user_id}", response_model=DeskSession | None)
def get_user_session(
    user_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    if str(current_user["_id"]) != user_id and current_user.get("role") != "admin":
        raise HTTPException(403, "Cannot view another user's session")
    return get_open_session_for_user(request.app.db, user_id)


# TODO: add to design
# TODO: consider auth
@router.get("/desk/{desk_id}", response_model=DeskSession | None)
def get_desk_open_session(
    desk_id: str,
    request: Request,
):
    return get_open_session_for_desk(request.app.db, desk_id)


@router.get("/{session_id}", response_model=DeskSession)
def get_session(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    s = request.app.db.desk_sessions.find_one({"_id": session_id})
    if s is None:
        raise HTTPException(404, "Session not found")
    if str(current_user["_id"]) != s["user_id"] and current_user.get("role") != "admin":
        raise HTTPException(403, "Cannot view another user's session")
    return s


@router.post(
    "/check-in", response_model=DeskSession, status_code=status.HTTP_201_CREATED
)
async def check_in(
    body: CheckInRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    try:
        return await start_session(
            app=request.app,
            user_id=str(current_user["_id"]),
            desk_id=body.desk_id,
        )
    except SessionConflict as e:
        raise HTTPException(409, str(e))


@router.post("/{session_id}/check-out", response_model=DeskSession)
async def check_out(
    session_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    s = request.app.db.desk_sessions.find_one({"_id": session_id})
    if s is None:
        raise HTTPException(404, "Session not found")
    if str(current_user["_id"]) != s["user_id"] and current_user.get("role") != "admin":
        raise HTTPException(403, "Cannot check out another user")
    try:
        return await end_session(request.app, session_id, reason="checkout")
    except SessionFinished:
        return request.app.db.desk_sessions.find_one({"_id": session_id})


@router.post(
    "/user/{user_id}/check-out",
    response_model=DeskSession,
    dependencies=[Depends(get_current_admin)],
)
async def check_out_user(user_id: str, request: Request):
    s = get_open_session_for_user(request.app.db, user_id)
    if s is None:
        raise HTTPException(404, "No open session for user")
    return await end_session(request.app, s["_id"], reason="checkout")


@router.post(
    "/desk/{desk_id}/check-out",
    response_model=list[DeskSession],
    dependencies=[Depends(get_current_admin)],
)
async def check_out_desk(desk_id: str, request: Request):
    open_sessions = get_open_sessions_for_desk(request.app.db, desk_id)
    # TODO: there never should be multiple open sessions for one desk
    return [
        await end_session(request.app, s["_id"], reason="checkout")
        for s in open_sessions
    ]


@router.patch("/{session_id}/status", response_model=DeskSession)
async def update_status(
    session_id: str,
    body: StatusUpdateRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    s = request.app.db.desk_sessions.find_one({"_id": session_id})
    if s is None:
        raise HTTPException(404, "Session not found")
    if str(current_user["_id"]) != s["user_id"] and current_user.get("role") != "admin":
        raise HTTPException(403, "Cannot change another user's status")
    try:
        return await set_status(request.app, session_id, body.status)
    except SessionFinished:
        raise HTTPException(409, "Session already finished")
