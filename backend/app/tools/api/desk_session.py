import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class DeskSessionAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/desk-sessions"
        self._client = client

    async def list_sessions(
        self, offset: int | None = None, limit: int | None = None
    ) -> list[dict]:
        try:
            params = {}
            if offset is not None:
                params["offset"] = offset
            if limit is not None:
                params["limit"] = limit

            res = await self._client.get(f"{self._base_url}/", params=params)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_user_session(self, user_id: str) -> dict | None:
        try:
            res = await self._client.get(f"{self._base_url}/user/{user_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_desk_open_session(self, desk_id: str) -> dict | None:
        try:
            res = await self._client.get(f"{self._base_url}/desk/{desk_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_session(self, session_id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/{session_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    # Might not return anything interesting
    async def check_in(self, desk_id: str) -> dict:
        try:
            res = await self._client.post(
                f"{self._base_url}/check-in", json={"desk_id": desk_id}
            )
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def check_out(self, session_id: str) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/{session_id}/check-out")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def check_out_desk(self, desk_id: str) -> list[dict]:
        try:
            res = await self._client.post(f"{self._base_url}/desk/{desk_id}/check-out")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def update_status(self, session_id: str, status: str) -> dict:
        try:
            res = await self._client.patch(
                f"{self._base_url}/{session_id}/status", json={"status": status}
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
