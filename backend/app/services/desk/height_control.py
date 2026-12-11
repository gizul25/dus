import logging
import uuid

from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from pymongo.database import Database

logger = logging.getLogger(__name__)

FORCE_HEIGHT_API_UPDATES = True
IS_TARGET_REACHED_THRESHOLD = 5
PROFILE_TARGET_RANGE = 5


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


class DeskNotFoundException(Exception):
    def __init__(self, desk_id: str):
        super().__init__(f"Desk not found: {desk_id}")


class DeskHeightOutOfBounds(Exception):
    def __init__(
        self, min_height_mm: int, max_height_mm: int, desired_desk_height_mm: int
    ):
        super().__init__(
            f"Desk requested to set height out of bounds. Requested {desired_desk_height_mm}, bounds: [{min_height_mm, max_height_mm}]"
        )


class HeightControlIntegration:
    async def set_desk_height(self, desk_id: str, desired_desk_height_mm: int):
        raise NotImplementedError

    async def send_event(self, topic: str, key: str, value: str):
        raise NotImplementedError

    async def get_desk_profile_height(self, desk_profile_id: str) -> int:
        raise NotImplementedError


class HeightControl:
    def __init__(self, db: Database, integration: HeightControlIntegration):
        self.db = db
        self.integration = integration

    # desired_desk_height_mm for Desk entity should only be modified through this method
    async def set_desk_desired_height(
        self, desk: Desk, desired_desk_height_mm: int | None
    ):
        logger.info(f"set_desk_desired_height for {desk.id} = {desired_desk_height_mm}")
        if desired_desk_height_mm is not None and (
            desired_desk_height_mm < desk.min_height_mm
            or desk.max_height_mm < desired_desk_height_mm
        ):
            raise DeskHeightOutOfBounds(
                desk.min_height_mm, desk.max_height_mm, desired_desk_height_mm
            )

        update_result = await run_in_threadpool(
            self.db.desks.update_one,
            {"_id": desk.id},
            {"$set": {"desired_desk_height_mm": desired_desk_height_mm}},
        )
        is_new_height = update_result.modified_count != 0
        if not is_new_height:
            logger.debug(
                f"Requested desired desk height for {desk.id}, but desired desk height remained unchanged"
            )

        if not is_new_height and not FORCE_HEIGHT_API_UPDATES:
            return

        if is_new_height:
            await self._update_current_desk_profile_validity(
                desk, desired_desk_height_mm
            )

        if (
            is_new_height
            and desired_desk_height_mm is None
            and desk.desired_desk_profile_id is not None
        ):
            update_result = await run_in_threadpool(
                self.db.desks.update_one,
                {"_id": desk.id},
                {
                    "$set": {
                        "desired_desk_profile_id": None,
                    }
                },
            )
            assert update_result.modified_count != 0
            # Update locally to prevent refetching
            desk.desired_desk_profile_id = None

        logger.debug(f"Interface asking to set {desired_desk_height_mm} for {desk.id}")
        if desired_desk_height_mm is not None:
            await self.integration.set_desk_height(desk.id, desired_desk_height_mm)

        # For now, use term "changed" as unhandled change, and "updated" for already handled change
        if is_new_height:
            await self.integration.send_event(
                "desk_desired_desk_height_updated", desk.id, str(desired_desk_height_mm)
            )

    async def set_desired_desk_profile(
        self, desk_id: str, desired_desk_profile_id: str
    ):
        # First get desk profile, then update. It could be that desk profile doesn't exist,
        # and we would set it immediately
        desk_height_mm = await self.integration.get_desk_profile_height(
            desired_desk_profile_id
        )

        update_result = await run_in_threadpool(
            self.db.desks.update_one,
            {"_id": desk_id},
            {
                "$set": {
                    "desired_desk_profile_id": desired_desk_profile_id,
                }
            },
        )

        if update_result.modified_count == 0:
            logger.warning(
                f"Tried setting desired desk profile for {desk_id}, nothing changed"
            )
            return

        desk = await self.get_desk(desk_id)
        await self.set_desk_desired_height(desk, desk_height_mm)

        await self.integration.send_event(
            "desk_desired_desk_profile_updated", desk.id, str(desired_desk_profile_id)
        )

    async def _update_current_desk_profile_validity(
        self, desk: Desk, desk_height_mm: int | None
    ):
        if desk.current_desk_profile_id is None:
            return
        if desk_height_mm is None:
            return

        desk_profile_height_mm = await self.integration.get_desk_profile_height(
            desk.current_desk_profile_id
        )
        if abs(desk_profile_height_mm - desk_height_mm) <= PROFILE_TARGET_RANGE:
            return

        await run_in_threadpool(
            self.db.desks.update_one,
            {"_id": desk.id},
            {"$set": {"current_desk_profile_id": None}},
        )
        # Update locally to prevent refetching
        desk.current_desk_profile_id = None

    async def on_desk_height_changed(self, desk_id: str, new_desk_height_mm: int):
        logger.info(f"on_desk_height_changed: {desk_id}, {new_desk_height_mm}")

        desk = await self.get_desk(desk_id)

        await self._update_current_desk_profile_validity(desk, new_desk_height_mm)

        if (
            desk.desired_desk_height_mm is not None
            and abs(desk.desired_desk_height_mm - new_desk_height_mm)
            <= IS_TARGET_REACHED_THRESHOLD
        ):
            logger.info(
                f"Desired desk height threshold {desk.desired_desk_height_mm} reached for {desk_id} with new height {new_desk_height_mm}"
            )

            if desk.desired_desk_profile_id is not None:
                update_result = await run_in_threadpool(
                    self.db.desks.update_one,
                    {"_id": desk_id},
                    {
                        "$set": {
                            "current_desk_profile_id": desk.desired_desk_profile_id,
                            "desired_desk_profile_id": None,
                        }
                    },
                )
                assert update_result.modified_count != 0
                # Update locally to prevent refetching
                desk.current_desk_profile_id = desk.desired_desk_profile_id
                desk.desired_desk_profile_id = None

            await self.set_desk_desired_height(desk, None)
        elif FORCE_HEIGHT_API_UPDATES:
            await self.set_desk_desired_height(desk, desk.desired_desk_height_mm)

    async def get_desk(self, desk_id: str) -> Desk:
        desk = await run_in_threadpool(self.db.desks.find_one, {"_id": desk_id})
        if desk is None:
            raise DeskNotFoundException(desk_id)

        desk = Desk(**desk)
        return desk
