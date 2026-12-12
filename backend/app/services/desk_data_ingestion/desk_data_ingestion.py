import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)

NEXT_REALTIME_DESK_FETCH_FREQ_S = 5
# TODO: update later to longer duration
NEXT_PERIODIC_DESK_FETCH_FREQ_S = 10


class LastDeskAPIFetch(BaseModel):
    # Matches desk ID
    id: str = Field(alias="_id")
    next_realtime_desk_fetch_timer_id: str = Field(...)
    next_periodic_desk_fetch_timer_id: str = Field(...)
    desk_last_fetched_error_time_s: int | None = Field(...)


class RealtimeDeskAPIData(BaseModel):
    id: str = Field(alias="_id")
    desk_id: str = Field(...)
    # Technically, automatically generated ID by MongoDB has timestamp information, but to keep consistency with existing codebase, timestamp is stored separately.
    timestamp: datetime = Field(...)
    desk_height_mm: int = Field(...)
    speed_mms: int = Field(...)


class PeriodicDeskAPIData(BaseModel):
    id: str = Field(alias="_id")
    desk_id: str = Field(...)
    # Technically, automatically generated ID by MongoDB has timestamp information, but to keep consistency with existing codebase, timestamp is stored separately.
    timestamp: datetime = Field(...)
    device_name: str = Field(...)
    manufacturer: str = Field(...)
    status: str = Field(...)
    is_position_lost: bool = Field(...)
    is_overload_protection_up: bool = Field(...)
    is_overload_protection_down: bool = Field(...)
    is_anti_collision: bool = Field(...)


class DeskDataIngestionIntegration:
    async def create_timer(self, timestamp: datetime):
        raise NotImplementedError

    async def get_desk_rest_id(self, desk_id: str):
        raise NotImplementedError

    async def get_desk_data(self, desk_rest_id: str):
        raise NotImplementedError

    async def send_event(self, topic: str, key: str, value: str):
        raise NotImplementedError


class DeskDataIngestion:
    def __init__(self, db: Database, integration: DeskDataIngestionIntegration):
        self.db = db
        self.integration = integration

    async def get_timer_data(self, timer_id: str):
        last_desk_api_fetch = await db_get_timer(self.db, timer_id)

        if last_desk_api_fetch is None:
            logger.warning(
                f"No last desk API fetch entity found for timer ID {timer_id}"
            )
            return None, None

        desk_id = last_desk_api_fetch["_id"]

        if last_desk_api_fetch["next_realtime_desk_fetch_timer_id"] == timer_id:
            return "realtime", desk_id
        if last_desk_api_fetch["next_periodic_desk_fetch_timer_id"] == timer_id:
            return "periodic", desk_id

    async def init_desk(self, desk_id: str):
        logger.info(f"Init desk: {desk_id}")
        raise Exception("event processing failed")

        # Any errors here will cause leaking timer resource
        next_realtime_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(
            seconds=NEXT_REALTIME_DESK_FETCH_FREQ_S
        )
        next_realtime_desk_fetch_timer_id = await self.integration.create_timer(
            next_realtime_desk_fetch_timestamp
        )

        next_periodic_desk_fetch_timestamp = datetime.now(timezone.utc) + timedelta(
            seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S
        )
        next_periodic_desk_fetch_timer_id = await self.integration.create_timer(
            next_periodic_desk_fetch_timestamp
        )

        last_desk_api_fetch = LastDeskAPIFetch(
            _id=desk_id,
            next_realtime_desk_fetch_timer_id=next_realtime_desk_fetch_timer_id,
            next_periodic_desk_fetch_timer_id=next_periodic_desk_fetch_timer_id,
            desk_last_fetched_error_time_s=None,
        )

        logger.debug(f"last_desk_api_fetch: {last_desk_api_fetch}")
        await db_set_last_desk_api_fetch(self.db, desk_id, last_desk_api_fetch)
        await self.integration.send_event(
            "desk_data_ingestion_init_desk", desk_id, desk_id
        )

    async def realtime_desk_fetch(self, desk_id: str):
        logger.info(f"Realtime timer fetch processing for {desk_id}")

        logger.debug(f"on_realtime_desk_fetch setting new timer for {desk_id}")
        fetch_timestamp = datetime.now(timezone.utc) + timedelta(
            seconds=NEXT_REALTIME_DESK_FETCH_FREQ_S
        )
        timer_id = await self.integration.create_timer(fetch_timestamp)

        await db_set_next_realtime_timer(self.db, desk_id, timer_id)

        desk_rest_id = await self.integration.get_desk_rest_id(desk_id)
        data = await self.integration.get_desk_data(desk_rest_id)

        realtime_desk_api_data = RealtimeDeskAPIData(
            _id=str(uuid.uuid4()),
            desk_id=desk_id,
            timestamp=datetime.now(),
            desk_height_mm=data["state"]["position_mm"],
            speed_mms=data["state"]["speed_mms"],
        )
        realtime_desk_api_data = await db_add_realtime_desk_data(self.db, realtime_desk_api_data)
        if not realtime_desk_api_data:
            return

        await self.integration.send_event(
            "desk_data_ingestion_realtime_desk_fetch", desk_id, realtime_desk_api_data
        )

    async def periodic_desk_fetch(self, desk_id: str):
        logger.info(f"Periodic timer fetch processing for {desk_id}")

        logger.debug(f"on_periodic_desk_fetch setting new timer for {desk_id}")
        fetch_timestamp = datetime.now(timezone.utc) + timedelta(
            seconds=NEXT_PERIODIC_DESK_FETCH_FREQ_S
        )
        timer_id = await self.integration.create_timer(fetch_timestamp)

        await db_set_next_periodic_timer(self.db, desk_id, timer_id)

        desk_rest_id = await self.integration.get_desk_rest_id(desk_id)
        data = await self.integration.get_desk_data(desk_rest_id)

        # TODO: use lastErrors to send to desk issue service
        periodic_desk_api_data = PeriodicDeskAPIData(
            _id=str(uuid.uuid4()),
            desk_id=desk_id,
            timestamp=datetime.now(),
            device_name=data["config"]["name"],
            manufacturer=data["config"]["manufacturer"],
            status=data["state"]["status"],
            is_position_lost=data["state"]["isPositionLost"],
            is_overload_protection_up=data["state"]["isOverloadProtectionUp"],
            is_overload_protection_down=data["state"]["isOverloadProtectionDown"],
            is_anti_collision=data["state"]["isAntiCollision"],
        )
        periodic_desk_api_data = await db_add_periodic_desk_data(self.db, periodic_desk_api_data)
        if not periodic_desk_api_data:
            return

        await self.integration.send_event(
            "desk_data_ingestion_periodic_desk_fetch",
            desk_id,
            periodic_desk_api_data["_id"],
        )


async def db_get_latest_realtime_desk_data(
    db: Database, id: str
) -> RealtimeDeskAPIData | None:
    return await db.realtime_desk_api_data.find_one({"desk_id": id}, sort=[("timestamp", -1)])


# TODO: Consider using parsed object
async def db_get_timer(db: Database, timer_id: str) -> dict | None:
    return await db.last_desk_api_fetch.find_one(
        {
            "$or": [
                {"next_realtime_desk_fetch_timer_id": timer_id},
                {"next_periodic_desk_fetch_timer_id": timer_id},
            ]
        }
    )


async def db_set_last_desk_api_fetch(
    db: Database, desk_id: str, last_desk_api_fetch: LastDeskAPIFetch
):
    last_desk_api_fetch = jsonable_encoder(last_desk_api_fetch)
    update_result = await db.last_desk_api_fetch.update_one(
        {"_id": desk_id}, {"$set": last_desk_api_fetch}, upsert=True
    )
    if update_result.modified_count != 0:
        logger.warning(f"Failed to update last desk API fetch for {desk_id}")
        return
    logger.info(f"Inserted new LastDeskAPIFetch for desk {desk_id}")


async def db_set_next_realtime_timer(db: Database, desk_id: str, timer_id: str):
    update_result = await db.last_desk_api_fetch.update_one(
        {"_id": desk_id}, {"$set": {"next_realtime_desk_fetch_timer_id": timer_id}}
    )
    if update_result.modified_count == 0:
        logger.warning(f"Failed to update realtime timer for {desk_id}")
    else:
        logger.debug(f"Updated realtime timer for {desk_id}")


async def db_add_realtime_desk_data(
    db: Database, realtime_desk_api_data: RealtimeDeskAPIData
) -> dict | None:
    desk_id = realtime_desk_api_data.desk_id
    try:
        realtime_desk_api_data = jsonable_encoder(realtime_desk_api_data)
        await db.realtime_desk_api_data.insert_one(realtime_desk_api_data)
        logger.info(f"Successfully pushed new realtime data for {desk_id}")

        return realtime_desk_api_data
    except DuplicateKeyError:
        logger.warning(
            f"Duplicate ID encountered while inserting realtime desk data {desk_id}"
        )


async def db_set_next_periodic_timer(db: Database, desk_id: str, timer_id: str):
    update_result = await db.last_desk_api_fetch.update_one(
        {"_id": desk_id}, {"$set": {"next_periodic_desk_fetch_timer_id": timer_id}}
    )
    if update_result.modified_count == 0:
        logger.warning(f"Failed to update periodic timer for {desk_id}")
    else:
        logger.debug(f"Updated periodic timer for {desk_id}")


async def db_add_periodic_desk_data(
    db: Database, periodic_desk_api_data: PeriodicDeskAPIData
) -> dict | None:
    desk_id = periodic_desk_api_data.desk_id
    try:
        periodic_desk_api_data = jsonable_encoder(periodic_desk_api_data)
        await db.periodic_desk_api_data.insert_one(periodic_desk_api_data)
        logger.info(f"Successfully pushed new periodic data for {desk_id}")
        return periodic_desk_api_data
    except DuplicateKeyError:
        logger.warning(
            f"Duplicate ID encountered while inserting periodic desk data {desk_id}"
        )
