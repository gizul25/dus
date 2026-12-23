import json
import logging
import uuid
from datetime import datetime, timedelta, timezone

from aiokafka import AIOKafkaConsumer
from dateutil.parser import parse as datetime_parse
from fastapi import (
    APIRouter,
    Body,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    status,
)
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from ...api import InvalidAPIResponseException
from ...dependencies import get_current_admin, get_current_user
from ..kafka import kafka_consumer_add
from ..task_handler import TaskHandler

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health-reminder", tags=["health_reminder"])


DEFAULT_SIT_DURATION_MIN = 20
DEFAULT_STAND_DURATION_MIN = 30
DEFAULT_WARNING_DURATION_S = 10

# TODO: multiple active timers for single user can exist if paused or checked-out. not desirable
# TODO: health reminder not destroyed on checked-out. frontend not updated. not desirable


class InvalidModeException(Exception):
    def __init__(self, mode: str):
        super().__init__(f"Invalid mode provided: {mode}")


class InvalidProfileModeException(Exception):
    def __init__(self, profile_id: str):
        super().__init__(f"Invalid profile ID for mode: {profile_id}")


class HealthReminderPreferencesNotFound(Exception):
    def __init__(self, user_id: str):
        super().__init__(f"Health reminder preferences not found for user ID {user_id}")


class HealthReminderNotFound(Exception):
    def __init__(self, reminder_id: str):
        super().__init__(f"Health reminder not found for ID {reminder_id}")


class HealthReminderTimerNotFound(Exception):
    def __init__(self, timer_id: str):
        super().__init__(f"Health reminder not found for timer ID {timer_id}")


class HealthReminder(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    desk_session_id: str
    last_unpaused_at: datetime
    time_duration_ms: int
    time_elapsed_before_pause_ms: int = 0
    is_active: bool = True
    is_paused: bool = False
    is_away_paused: bool = False
    is_user_paused: bool = False
    next_reminder_timer_id: str | None = None
    next_desk_profile_id: str | None = None
    automatic_warning_timer_id: str | None = None


class HealthReminderClient(BaseModel):
    id: str = Field(alias="_id")
    desk_session_id: str
    last_unpaused_at: datetime
    time_duration_ms: int
    time_elapsed_before_pause_ms: int
    is_paused: bool
    is_away_paused: bool
    is_user_paused: bool
    next_profile_name: str


class HealthReminderCreate(BaseModel):
    session_id: str
    user_id: str
    desk_id: str


class HealthReminderPreferences(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    is_enabled: bool = True
    sit_duration: int = Field(gt=0)
    stand_duration: int = Field(gt=0)
    warning_duration_s: int = Field(gt=0)
    main_sitting_profile_id: str | None = None
    main_standing_profile_id: str | None = None
    middle_desk_height_threshold: float | None = None
    is_automatic: bool = False


class HealthReminderPreferencesUpdateService(BaseModel):
    sit_duration: int = Field(gt=0)
    stand_duration: int = Field(gt=0)
    warning_duration_s: int = Field(gt=0)
    main_sitting_profile_id: str | None = None
    main_standing_profile_id: str | None = None
    is_automatic: bool = False


class HealthReminderPreferencesUpdateClient(BaseModel):
    sit_duration: int = Field(gt=0)
    stand_duration: int = Field(gt=0)
    warning_duration_s: int = Field(gt=0)
    is_automatic: bool = False


async def lifespan_start(app: FastAPI):
    consumer = AIOKafkaConsumer(
        "desk_session_started",
        "timer_triggered",
        "user_created",
        group_id="health_reminder",
        bootstrap_servers="kafka:9092",
        retry_backoff_ms=1000,
    )
    await kafka_consumer_add(app, consumer, on_kafka_event)


async def on_kafka_event(
    app: FastAPI, task_handler: TaskHandler, topic: str, key: bytes, value: bytes
):
    match topic:
        case "desk_session_started":
            session_id = key.decode("utf-8")
            data = json.loads(value.decode("utf-8"))

            task_handler.create_task(
                on_desk_session_started(
                    app, session_id, data["user_id"], data["desk_id"]
                )
            )
        case "timer_triggered":
            timer_id = value.decode("utf-8")
            ty, reminder = await get_timer_data(app, timer_id)
            if ty == "reminder":
                task_handler.create_task(
                    on_next_reminder_timer_triggered(app, reminder)
                )
            if ty == "warning":
                task_handler.create_task(
                    on_automatic_warning_timer_triggered(app, reminder)
                )
        case "user_created":
            user_id = value.decode("utf-8")
            task_handler.create_task(setup_user(app, user_id))


@router.get(
    "/preferences",
    response_model=list[HealthReminderPreferences],
    dependencies=[Depends(get_current_admin)],
)
async def list_all_health_reminder_preferences(
    request: Request, offset: int = 0, limit: int = 100
):
    return await db_get_all_health_preferences(request.app.db_async, offset, limit)


@router.get("/preferences/user", response_model=HealthReminderPreferences)
async def get_user_health_reminder_preferences(
    request: Request, current_user: dict = Depends(get_current_user)
):
    return await _get_health_reminder_preferences(request.app, current_user["_id"])


@router.get("/preferences/{user_id}", response_model=HealthReminderPreferences)
async def get_health_reminder_preferences(user_id: str, request: Request):
    return await _get_health_reminder_preferences(request.app, user_id)


async def _get_health_reminder_preferences(app: FastAPI, user_id: str):
    default_preferences = HealthReminderPreferences(
        _id="0",  # will be filled in later
        user_id=user_id,
        sit_duration=DEFAULT_SIT_DURATION_MIN,
        stand_duration=DEFAULT_STAND_DURATION_MIN,
        warning_duration_s=DEFAULT_WARNING_DURATION_S,
    )
    preferences = await db_get_user_health_preferences_or_default(
        app.db_async, user_id, default_preferences
    )
    return preferences


@router.put("/preferences/user", response_model=HealthReminderPreferences)
async def update_user_health_reminder_preferences(
    request: Request,
    profile: HealthReminderPreferencesUpdateClient,
    current_user: dict = Depends(get_current_user),
):
    return await db_update_user_health_preferences_client(
        request.app.db_async, current_user["_id"], profile
    )


@router.put(
    "/preferences/{user_id}",
    response_model=HealthReminderPreferences,
    dependencies=[Depends(get_current_admin)],
)
async def update_health_reminder_preferences_service(
    user_id: str,
    request: Request,
    profile: HealthReminderPreferencesUpdateService,
):
    return await _update_health_reminder_preferences(request.app, profile, user_id)


async def _update_health_reminder_preferences(
    app: FastAPI, profile: HealthReminderPreferencesUpdateService, user_id: str
):
    if profile.main_sitting_profile_id is None:
        raise HTTPException(status_code=404, detail="Sitting profile not found")
    if profile.main_standing_profile_id is None:
        raise HTTPException(status_code=404, detail="Standing profile not found")

    sitting_profile_height = await get_profile_height(
        app, user_id, profile.main_sitting_profile_id
    )
    standing_profile_height = await get_profile_height(
        app, user_id, profile.main_standing_profile_id
    )
    if sitting_profile_height is None:
        raise HTTPException(status_code=404, detail="Sitting profile not found")
    if standing_profile_height is None:
        raise HTTPException(status_code=404, detail="Sitting profile not found")

    # Still can be circumvented by modifying desk profile height after call, but it will not update
    # desk middle height
    if sitting_profile_height > standing_profile_height:
        raise HTTPException(
            status_code=422, detail="Sitting height is greater than standing height"
        )
    middle_height = (sitting_profile_height + standing_profile_height) // 2

    return await db_update_user_health_preferences_service(
        app.db_async, user_id, profile, middle_height
    )


# /all is a bit unconventional, but it is only meant for admins
@router.get(
    "/reminders/all",
    response_model=list[HealthReminder],
    dependencies=[Depends(get_current_admin)],
)
async def get_all_health_reminders(request: Request, offset: int = 0, limit: int = 100):
    return await db_get_all_health_reminders(request.app.db_async, offset, limit)


@router.get("/reminders/user", response_model=HealthReminderClient)
async def get_active_user_reminder(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["_id"]
    reminder = await db_get_active_user_health_reminder(request.app.db_async, user_id)
    if reminder is None:
        raise HTTPException(404, "Active user health reminder not found")

    return await _convert_to_reminder_client(request.app, reminder)


async def _convert_to_reminder_client(app: FastAPI, reminder: HealthReminder):
    next_profile_id = reminder.next_desk_profile_id
    next_profile_name = await get_profile_name(app, reminder.user_id, next_profile_id)
    return HealthReminderClient(
        _id=reminder.id,
        desk_session_id=reminder.desk_session_id,
        last_unpaused_at=reminder.last_unpaused_at,
        time_duration_ms=reminder.time_duration_ms,
        time_elapsed_before_pause_ms=reminder.time_elapsed_before_pause_ms,
        is_paused=reminder.is_paused,
        is_away_paused=reminder.is_away_paused,
        is_user_paused=reminder.is_user_paused,
        next_profile_name=next_profile_name,
    )


@router.get(
    "/reminders/{id}",
    response_model=HealthReminder,
    dependencies=[Depends(get_current_admin)],
)
async def get_reminder(
    reminder_id: str,
    request: Request,
):
    reminder = await db_get_reminder(request.app.db_async, reminder_id)
    if reminder is None:
        raise HTTPException(404, "Health reminder not found")
    return reminder


@router.post(
    "/reminders",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(get_current_admin)],
)
async def create_reminder(
    request: Request,
    create_data: HealthReminderCreate,
):
    await spawn_health_reminder(
        request.app, create_data.session_id, create_data.user_id, create_data.desk_id
    )


@router.post(
    "/reminders/user",
    response_model=HealthReminderClient,
)
async def create_user_reminder(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["_id"]
    # TODO: convert this call 404 to proper 404
    desk_session = await get_user_desk_session(request.app, user_id)
    logger.info(f"desk_session: {desk_session}")
    session_id = desk_session["id"]
    desk_id = desk_session["desk_id"]

    await spawn_health_reminder(request.app, session_id, user_id, desk_id)

    reminder = await db_get_active_user_health_reminder(request.app.db_async, user_id)
    return await _convert_to_reminder_client(request.app, reminder)


@router.put("/reminders/{id}/user_pause", response_model=HealthReminderClient)
async def pause_reminder(
    id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    is_paused: bool = Body(...),
):
    # TODO: don't forget to validate user
    await on_health_reminder_user_paused(request.app, id, is_paused)
    reminder = await db_get_reminder(request.app.db_async, id)
    return await _convert_to_reminder_client(request.app, reminder)


@router.put("/reminders/{id}/cancel", response_model=HealthReminderClient)
async def cancel_reminder(
    id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    # TODO: validate user
    await on_health_reminder_cancelled(request.app, id)
    reminder = await db_get_reminder(request.app.db_async, id)
    return await _convert_to_reminder_client(request.app, reminder)


@router.put("/reminders/{id}/extend", response_model=HealthReminderClient)
async def extend_reminder(
    id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
    duration_s: int = Body(...),
):
    # TODO: validate user
    await _extend_health_reminder(request.app, id, duration_s)
    reminder = await db_get_reminder(request.app.db_async, id)
    return await _convert_to_reminder_client(request.app, reminder)


async def _extend_health_reminder(app: FastAPI, id: str, duration_s: int):
    logger.info(f"_extend_health_reminder {id}, {duration_s}")

    reminder = await db_get_reminder(app.db_async, id)
    preferences = await db_get_user_health_preferences(app.db_async, reminder.user_id)
    await _delete_timers(app, reminder)

    reminder.time_duration_ms += duration_s * 1000

    time_reminder_remaining_ms = (
        reminder.time_duration_ms - reminder.time_elapsed_before_pause_ms
    )

    reminder_timestamp = reminder.last_unpaused_at + timedelta(
        milliseconds=time_reminder_remaining_ms
    )
    reminder.next_reminder_timer_id = await create_timer(app, reminder_timestamp)

    automatic_warning_timestamp = reminder_timestamp - timedelta(
        seconds=preferences.warning_duration_s
    )
    # TODO: warning timer too early check
    reminder.automatic_warning_timer_id = await create_timer(
        app, automatic_warning_timestamp
    )

    await db_set_timers(app.db_async, reminder)


async def on_desk_session_started(
    app: FastAPI, session_id: str, user_id: str, desk_id: str
):
    return await spawn_health_reminder(app, session_id, user_id, desk_id)


async def on_next_reminder_timer_triggered(app: FastAPI, reminder: HealthReminder):
    # TODO: reminder not print as neatly. If that's the case, print ID instead
    logger.info(f"on_next_reminder_timer_triggered {reminder}")
    preferences = await db_get_user_health_preferences(app.db_async, reminder.user_id)

    if preferences.is_automatic:
        next_profile_id = reminder.next_desk_profile_id
        next_profile_name = await get_profile_name(
            app, reminder.user_id, next_profile_id
        )
        await send_notification(
            app,
            reminder.user_id,
            {
                "ty": "automatic_reminder_warning",
                "message": f"Switching desk profile to {next_profile_name} profile.",
            },
        )

        desk_id = await get_desk_session_desk_id(app, reminder.desk_session_id)
        await desk_set_desired_profile(app, desk_id, reminder.next_desk_profile_id)
    else:
        mode = get_mode_from_profile_id(preferences, reminder.next_desk_profile_id)
        MODE_ACTIONS = {"stand": "stand up", "sit": "sit down"}
        action = MODE_ACTIONS[mode]
        await send_notification(
            app,
            reminder.user_id,
            {
                "ty": "manual_reminder",
                "message": f"Your health reminder time has passed. Time to {action}!",
            },
        )

    await _delete_timers(app, reminder)
    await db_complete_reminder(app.db_async, reminder.id)
    logger.info(f"reminder timer for {reminder} processed successfully")


async def on_automatic_warning_timer_triggered(app: FastAPI, reminder: HealthReminder):
    logger.info(f"on_automatic_warning_timer_triggered {reminder}")
    preferences = await db_get_user_health_preferences(app.db_async, reminder.user_id)

    next_profile_id = reminder.next_desk_profile_id
    next_profile_name = await get_profile_name(app, reminder.user_id, next_profile_id)

    await send_notification(
        app,
        reminder.user_id,
        {
            "ty": "automatic_reminder_warning",
            "message": f"Desk will automatically switch to {next_profile_name} profile in {preferences.warning_duration_s} seconds.",
        },
    )

    await db_clear_next_warning_timer(app.db_async, reminder.id)


async def on_health_reminder_user_paused(
    app: FastAPI, reminder_id: str, user_paused: bool
):
    logger.info(f"on_health_reminder_user_paused {reminder_id}, {user_paused}")
    reminder = await db_get_reminder(app.db_async, reminder_id)
    await db_set_is_user_paused(app.db_async, reminder_id, user_paused)

    old_is_paused = reminder.is_away_paused or reminder.is_user_paused
    new_is_paused = reminder.is_away_paused or user_paused
    if old_is_paused != new_is_paused:
        await on_health_reminder_paused(app, reminder_id, new_is_paused)


async def on_health_reminder_away_paused(
    app: FastAPI, reminder_id: str, away_paused: bool
):
    logger.info(f"on_health_reminder_away_paused {reminder_id}, {away_paused}")
    reminder = await db_get_reminder(app.db_async, reminder_id)
    await db_set_is_away_paused(app.db_async, reminder_id, away_paused)

    old_is_paused = reminder.is_away_paused or reminder.is_user_paused
    new_is_paused = away_paused or reminder.is_user_paused
    if old_is_paused != new_is_paused:
        await on_health_reminder_paused(app, reminder_id, new_is_paused)


async def on_health_reminder_paused(app: FastAPI, reminder_id: str, is_paused: bool):
    logger.info(f"on_health_reminder_paused {reminder_id}, {is_paused}")

    reminder = await db_get_reminder(app.db_async, reminder_id)
    preferences = await db_get_user_health_preferences(app.db_async, reminder.user_id)
    if reminder.is_paused == is_paused:
        logger.warning(f"duplicate paused call detected {reminder_id} {is_paused}")
        return

    await db_set_is_paused(app.db_async, reminder_id, is_paused)

    if is_paused:
        time_since_last_unpaused_ms = int(
            (datetime.now(timezone.utc) - reminder.last_unpaused_at)
            / timedelta(milliseconds=1)
        )
        reminder.time_elapsed_before_pause_ms += time_since_last_unpaused_ms

        await _delete_timers(app, reminder)
        await db_clear_timers(app.db_async, reminder)
    else:
        reminder.last_unpaused_at = datetime.now(timezone.utc)
        time_reminder_remaining_ms = (
            reminder.time_duration_ms - reminder.time_elapsed_before_pause_ms
        )

        reminder_timestamp = reminder.last_unpaused_at + timedelta(
            milliseconds=time_reminder_remaining_ms
        )
        reminder.next_reminder_timer_id = await create_timer(app, reminder_timestamp)

        automatic_warning_timestamp = reminder_timestamp - timedelta(
            seconds=preferences.warning_duration_s
        )
        # TODO: warning timer too early check
        reminder.automatic_warning_timer_id = await create_timer(
            app, automatic_warning_timestamp
        )

        await db_set_timers(app.db_async, reminder)


async def setup_user(app: FastAPI, user_id: str):
    logger.info(f"setup_user {user_id}")

    # Health reminder services depend heavily on profiles, and they must be created prior. Due to this ordering dependency
    # create profiles here too.
    standing_profile_id = await app.desk_profile_api.create_user_desk_profile(
        {
            "name": "Standing",
            "desk_height_mm": 1050,
            "is_default": True,
        },
        user_id,
    )
    sitting_profile_id = await app.desk_profile_api.create_user_desk_profile(
        {
            "name": "Sitting",
            "desk_height_mm": 680,
            "is_default": True,
        },
        user_id,
    )
    await app.desk_profile_api.create_user_desk_profile(
        {
            "name": "Reading",
            "desk_height_mm": 720,
        },
        user_id,
    )
    await app.desk_profile_api.create_user_desk_profile(
        {
            "name": "Meeting",
            "desk_height_mm": 800,
        },
        user_id,
    )

    preferences = await _get_health_reminder_preferences(app, user_id)
    preferences.main_sitting_profile_id = sitting_profile_id
    preferences.main_standing_profile_id = standing_profile_id
    await _update_health_reminder_preferences(app, preferences, user_id)
    logger.info(f"user setup complete for {user_id}")


async def _delete_timers(app: FastAPI, reminder: HealthReminder):
    if reminder.next_reminder_timer_id is not None:
        await delete_timer(app, reminder.next_reminder_timer_id)
    if reminder.automatic_warning_timer_id is not None:
        await delete_timer(app, reminder.automatic_warning_timer_id)


# Call is idempotent. Cancelling already cancelled task does nothing special.
async def on_health_reminder_cancelled(app: FastAPI, reminder_id: str):
    reminder = await db_get_reminder(app.db_async, reminder_id)
    await _delete_timers(app, reminder)
    await db_complete_reminder(app.db_async, reminder_id)


async def spawn_health_reminder(
    app: FastAPI, session_id: str, user_id: str, desk_id: str
):
    logger.info(f"spawn_health_reminder {session_id}, {user_id}, {desk_id}")
    preferences = await db_get_user_health_preferences(app.db_async, user_id)

    if not preferences.is_enabled:
        return

    next_mode = await determine_next_mode(app, preferences, desk_id)
    time_duration_ms = get_mode_duration_ms(preferences, next_mode)
    next_desk_profile_id = get_mode_profile_id(preferences, next_mode)

    last_unpaused_at = datetime.now(timezone.utc)
    reminder_timestamp = last_unpaused_at + timedelta(milliseconds=time_duration_ms)
    reminder_timer_id = await create_timer(app, reminder_timestamp)

    health_reminder = HealthReminder(
        _id=str(uuid.uuid4()),
        user_id=user_id,
        desk_session_id=session_id,
        last_unpaused_at=last_unpaused_at,
        time_duration_ms=time_duration_ms,
        next_reminder_timer_id=reminder_timer_id,
        next_desk_profile_id=next_desk_profile_id,
    )
    if preferences.is_automatic:
        automatic_warning_timestamp = reminder_timestamp - timedelta(
            seconds=preferences.warning_duration_s
        )
        # TODO: warning timer too early check

        automatic_warning_timer_id = await create_timer(
            app, automatic_warning_timestamp
        )
        health_reminder.automatic_warning_timer_id = automatic_warning_timer_id

    reminder_id = await db_create_health_reminder(app.db_async, health_reminder)
    logger.info(f"health reminder {reminder_id} spawned successfully")


async def determine_next_mode(
    app: FastAPI, preferences: HealthReminderPreferences, desk_id: str
):
    latest_realtime_data = (
        await app.desk_data_ingestion_api.get_latest_realtime_desk_data(desk_id)
    )
    current_desk_height = latest_realtime_data["desk_height_mm"]
    middle_desk_height_threshold = preferences.middle_desk_height_threshold

    if current_desk_height < middle_desk_height_threshold:
        return "stand"
    else:
        return "sit"


def get_mode_duration_ms(preferences: HealthReminderPreferences, mode: str) -> int:
    if mode == "sit":
        return preferences.sit_duration * 60 * 1000
    if mode == "stand":
        return preferences.stand_duration * 60 * 1000
    raise InvalidModeException(mode)


def get_mode_profile_id(preferences: HealthReminderPreferences, mode: str) -> str:
    if mode == "sit":
        return preferences.main_sitting_profile_id
    if mode == "stand":
        return preferences.main_standing_profile_id
    raise InvalidModeException(mode)


def get_mode_from_profile_id(
    preferences: HealthReminderPreferences, profile_id: str
) -> str:
    if profile_id == preferences.main_sitting_profile_id:
        return "sit"
    if profile_id == preferences.main_standing_profile_id:
        return "stand"
    raise InvalidProfileModeException(profile_id)


# Raises exception if not found
async def db_get_user_health_preferences(
    db: AsyncDatabase, user_id: str
) -> HealthReminderPreferences:
    preferences = await db.health_preferences.find_one({"user_id": user_id})
    if not preferences:
        raise HealthReminderPreferencesNotFound(user_id)
    preferences = HealthReminderPreferences(**preferences)
    return preferences


async def db_get_user_health_preferences_or_default(
    db: AsyncDatabase, user_id: str, default: HealthReminderPreferences
) -> HealthReminderPreferences:
    preferences = await db.health_preferences.find_one({"user_id": user_id})
    if preferences:
        preferences = HealthReminderPreferences(**preferences)
        return preferences

    preferences = default.copy()
    preferences.id = str(uuid.uuid4())
    data = jsonable_encoder(preferences)
    await db.health_preferences.insert_one(data)
    return preferences


async def db_get_all_health_preferences(
    db: AsyncDatabase, offset: int, limit: int
) -> list[HealthReminderPreferences]:
    health_preferences = (
        db.health_preferences.find({}).sort("_id", 1).skip(offset).limit(limit)
    )
    preferences_list = await health_preferences.to_list()
    preferences = [
        HealthReminderPreferences(**preferences) for preferences in preferences_list
    ]
    return preferences


async def db_update_user_health_preferences_client(
    db: AsyncDatabase, user_id: str, profile: HealthReminderPreferencesUpdateClient
) -> HealthReminderPreferences:
    data = jsonable_encoder(profile)
    await db.health_preferences.update_one(
        {"user_id": user_id},
        {"$set": data},
    )

    preferences = await db.health_preferences.find_one({"user_id": user_id})
    preferences = HealthReminderPreferences(**preferences)
    return preferences


async def db_update_user_health_preferences_service(
    db: AsyncDatabase,
    user_id: str,
    profile: HealthReminderPreferencesUpdateService,
    middle_height: int,
) -> HealthReminderPreferences:
    data = jsonable_encoder(profile)
    data["middle_desk_height_threshold"] = middle_height
    await db.health_preferences.update_one(
        {"user_id": user_id},
        {"$set": data},
    )

    preferences = await db.health_preferences.find_one({"user_id": user_id})
    preferences = HealthReminderPreferences(**preferences)
    return preferences


async def db_get_all_health_reminders(
    db: AsyncDatabase, offset: int, limit: int
) -> list[HealthReminder]:
    health_reminders = (
        db.health_reminders.find({}).sort("_id", 1).skip(offset).limit(limit)
    )
    reminders_list = await health_reminders.to_list()
    reminders = [HealthReminder(**reminder) for reminder in reminders_list]
    return reminders


# Returns ID
async def db_create_health_reminder(
    db: AsyncDatabase, health_reminder: HealthReminder
) -> str:
    data = jsonable_encoder(health_reminder)
    res = await db.health_reminders.insert_one(data)
    return res.inserted_id


async def db_get_reminder(db: AsyncDatabase, reminder_id: str) -> HealthReminder:
    reminder = await db.health_reminders.find_one({"_id": reminder_id})
    if not reminder:
        raise HealthReminderNotFound(reminder_id)
    reminder = HealthReminder(**reminder)
    return reminder


async def db_get_active_user_health_reminder(
    db: AsyncDatabase, user_id: str
) -> HealthReminder | None:
    reminder = await db.health_reminders.find_one(
        {"user_id": user_id, "is_active": True}
    )
    if not reminder:
        return
    reminder = HealthReminder(**reminder)
    return reminder


async def db_get_reminder_from_timer(
    db: AsyncDatabase, timer_id: str
) -> HealthReminder:
    reminder = await db.health_reminders.find_one(
        {
            "$or": [
                {"next_reminder_timer_id": timer_id},
                {"automatic_warning_timer_id": timer_id},
            ]
        }
    )
    if not reminder:
        raise HealthReminderTimerNotFound(timer_id)
    reminder = HealthReminder(**reminder)
    return reminder


async def db_clear_timers(db: AsyncDatabase, reminder: HealthReminder):
    await db.health_reminders.update_one(
        {"_id": reminder.id},
        {
            "$set": {
                "next_reminder_timer_id": None,
                "automatic_warning_timer_id": None,
                "time_elapsed_before_pause_ms": reminder.time_elapsed_before_pause_ms,
            }
        },
    )


async def db_clear_next_warning_timer(db: AsyncDatabase, reminder_id: str):
    await db.health_reminders.update_one(
        {"_id": reminder_id},
        {
            "$set": {
                "automatic_warning_timer_id": None,
            }
        },
    )


async def db_set_timers(db: AsyncDatabase, reminder: HealthReminder):
    await db.health_reminders.update_one(
        {"_id": reminder.id},
        {
            "$set": {
                "time_duration_ms": reminder.time_duration_ms,
                "next_reminder_timer_id": reminder.next_reminder_timer_id,
                "automatic_warning_timer_id": reminder.automatic_warning_timer_id,
                "last_unpaused_at": str(reminder.last_unpaused_at),
            }
        },
    )


# Clears timers and sets is_active to False
async def db_complete_reminder(db: AsyncDatabase, reminder_id: str):
    await db.health_reminders.update_one(
        {"_id": reminder_id},
        {
            "$set": {
                "is_active": False,
                "next_reminder_timer_id": None,
                "automatic_warning_timer_id": None,
            }
        },
    )


async def db_set_automatic_warning_timer(
    db: AsyncDatabase, reminder_id: str, timer_id: str
):
    await db.health_reminders.update_one(
        {"_id": reminder_id}, {"$set": {"automatic_warning_timer_id": timer_id}}
    )


async def db_set_is_user_paused(
    db: AsyncDatabase, reminder_id: str, is_user_paused: bool
):
    await db.health_reminders.update_one(
        {"_id": reminder_id}, {"$set": {"is_user_paused": is_user_paused}}
    )


async def db_set_is_away_paused(
    db: AsyncDatabase, reminder_id: str, is_away_paused: bool
):
    await db.health_reminders.update_one(
        {"_id": reminder_id}, {"$set": {"is_away_paused": is_away_paused}}
    )


async def db_set_is_paused(db: AsyncDatabase, reminder_id: str, is_paused: bool):
    await db.health_reminders.update_one(
        {"_id": reminder_id}, {"$set": {"is_paused": is_paused}}
    )


# This also clears time_elapsed_before_pause to 0
async def db_update_next_reminder_timer(
    db: AsyncDatabase, reminder_id: str, next_reminder_timer_id: str
):
    await db.health_reminders.update_one(
        {"_id": reminder_id},
        {"$set": {"next_reminder_timer_id": next_reminder_timer_id}},
    )


async def create_timer(app: FastAPI, timestamp: datetime) -> str:
    return await app.timer_api.create_timer({"trigger_timestamp": str(timestamp)})


async def get_timer_timestamp(app: FastAPI, timer_id: str) -> datetime:
    timer = await app.timer_api.get_timer(timer_id)
    timestamp = timer["trigger_timestamp"]
    return datetime_parse(timestamp)


async def delete_timer(app: FastAPI, timer_id: str):
    try:
        await app.timer_api.delete_timer(timer_id)
    except InvalidAPIResponseException as e:
        if e.res.status_code == 404:
            logger.warning(f"Failed to delete timer {timer_id} as it was not found.")
            return
        raise


async def get_desk_session_user_id(app: FastAPI, desk_session_id: str) -> str:
    desk_session = await app.desk_session_api.get_session(desk_session_id)
    return desk_session["user_id"]


async def get_desk_session_desk_id(app: FastAPI, desk_session_id: str) -> str:
    desk_session = await app.desk_session_api.get_session(desk_session_id)
    return desk_session["desk_id"]


async def get_user_desk_session(app: FastAPI, user_id: str) -> dict:
    return await app.desk_session_api.get_user_session(user_id)


async def get_timer_data(app: FastAPI, timer_id: str) -> (str, HealthReminder):
    reminder = await db_get_reminder_from_timer(app.db_async, timer_id)

    if reminder.next_reminder_timer_id == timer_id:
        return "reminder", reminder
    if reminder.automatic_warning_timer_id == timer_id:
        return "warning", reminder


async def send_notification(app: FastAPI, user_id: str, body: dict):
    await app.websocket_api.send_multicast_message_json(
        user_id, {"ty": "notification", "body": body}
    )


async def get_profile_name(app: FastAPI, user_id: str, profile_id: str) -> str:
    profile = await app.desk_profile_api.get_user_desk_profile(user_id, profile_id)
    return profile["name"]


# TODO: None result untested
async def get_profile_height(app: FastAPI, user_id: str, profile_id: str) -> int | None:
    profile = await app.desk_profile_api.get_user_desk_profile(user_id, profile_id)
    return profile["desk_height_mm"]


async def desk_set_desired_profile(app: FastAPI, desk_id: str, profile_id: str):
    await app.desk_api.set_desired_desk_profile(desk_id, profile_id)
