import logging

from fastapi import run_in_threadpool
from pymongo.database import Database

from . import Desk

logger = logging.getLogger(__name__)

FORCE_HEIGHT_API_UPDATES = True
IS_TARGET_REACHED_THRESHOLD = 5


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


class HeightControlInterface:
    async def set_desk_height(self, desk_id: str, desired_desk_height_mm: int):
        raise NotImplementedError

    async def send_event(self, topic: str, key: str, value: str):
        raise NotImplementedError

    async def get_desk_profile_height(self, desk_profile_id: str) -> int:
        raise NotImplementedError


class HeightControl:
    def __init__(self, db: Database, interface: HeightControlInterface):
        self.db = db
        self.interface = interface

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

        # Set desk height in DB, update DB, if it's same skip other parts
        # TODO: does it work?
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
            await run_in_threadpool(
                self.db.desks.update_one,
                {"_id": desk.id},
                {"$set": {"current_desk_profile_id": None}},
            )

        logger.debug(f"Interface asking to set {desired_desk_height_mm} for {desk.id}")
        if desired_desk_height_mm is None:
            await self.interface.set_desk_height(desk.id, desired_desk_height_mm)

        # For now, use term "changed" as unhandled change, and "updated" for already handled change
        if is_new_height:
            await self.interface.send_event(
                "desk_desired_desk_height_updated", desk.id, str(desired_desk_height_mm)
            )

    async def set_desired_desk_profile(
        self, desk_id: str, desired_desk_profile_id: str
    ):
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
            logger.warning(f"Tried setting desired desk profile for {desk_id}, nothing changed")
            return

        desk_height_mm = await self.interface.get_desk_profile_height(
            desired_desk_profile_id
        )

        desk = await run_in_threadpool(self.db.desks.find_one, {"_id": desk_id})
        desk = Desk(desk)
        if desk is None:
            raise DeskNotFoundException(desk_id)
        await self.set_desk_desired_height(desk, desk_height_mm)

        self.interface.send_event(
            "desk_desired_desk_height_updated", desk.id, str(desired_desk_profile_id)
        )

    async def on_desk_height_changed(self, desk_id: str, new_desk_height_mm: int):
        logger.info(f"on_desk_height_changed: {desk_id}, {new_desk_height_mm}")

        desk = await run_in_threadpool(self.db.desks.find_one, {"_id": desk_id})
        desk = Desk(desk)
        if desk is None:
            raise DeskNotFoundException(desk_id)

        if (
            abs(desk.desired_desk_height_mm - new_desk_height_mm)
            <= IS_TARGET_REACHED_THRESHOLD
        ):
            logger.info(
                f"Desired desk height threshold {desk.desired_desk_height_mm} reached for {desk_id} with new height {new_desk_height_mm}"
            )
            update_result = await run_in_threadpool(
                self.db.desks.update_one,
                {"_id": desk_id},
                {
                    "$set": {
                        "current_desk_profile_id": desk.pending_desk_profile_id,
                        "pending_desk_profile_id": None,
                    }
                },
            )
            assert update_result.modified_count != 0

            await self.set_desk_desired_height(desk, None)
        elif FORCE_HEIGHT_API_UPDATES:
            await self.set_desk_desired_height(desk, desk.desired_desk_height_mm)
