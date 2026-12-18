import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class HealthReminderAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/health-reminder"
        self._client = client

    async def list_health_preferences(
        self, offset: int | None = None, limit: int | None = None
    ) -> list[dict]:
        try:
            params = {}
            if offset is not None:
                params["offset"] = offset
            if limit is not None:
                params["limit"] = limit

            res = await self._client.get(f"{self._base_url}/preferences", params=params)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_user_health_reminder_preferences(self) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/preferences/user")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_health_reminder_preferences(self, user_id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/preferences/{user_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def update_user_health_reminder_preferences(self, req: dict) -> dict:
        try:
            res = await self._client.put(f"{self._base_url}/preferences/user", json=req)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def update_health_reminder_preferences_service(
        self, user_id: str, req: dict
    ) -> dict:
        try:
            res = await self._client.put(
                f"{self._base_url}/preferences/{user_id}", json=req
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_health_reminder(self, req: dict) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/reminders", json=req)
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_user_health_reminder(self) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/reminders/user")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def pause_health_reminder(self, reminder_id: str, is_paused: bool) -> dict:
        try:
            res = await self._client.put(
                f"{self._base_url}/reminders/{reminder_id}/user_pause", data=is_paused
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def cancel_health_reminder(self, reminder_id: str) -> dict:
        try:
            res = await self._client.put(
                f"{self._base_url}/reminders/{reminder_id}/cancel"
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def extend_health_reminder(self, reminder_id: str) -> dict:
        try:
            res = await self._client.put(
                f"{self._base_url}/reminders/{reminder_id}/extend"
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
