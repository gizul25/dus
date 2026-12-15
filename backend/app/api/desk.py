import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class DeskAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/desks"
        self._client = client

    async def get_desks(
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

    async def get_desk(self, id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/{id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_desk(self, req: dict) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/", json=req)
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def update_desk(self, id: str, req: dict) -> dict:
        try:
            res = await self._client.put(f"{self._base_url}/{id}", json=req)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def delete_desk(self, id: str):
        try:
            res = await self._client.delete(f"{self._base_url}/{id}")
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def set_desired_desk_height(
        self, id: str, desired_desk_height_mm: int | None
    ):
        try:
            res = await self._client.put(
                f"{self._base_url}/{id}/desired_desk_height",
                data=str(desired_desk_height_mm),
            )
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def set_desired_desk_profile(self, id: str, desired_desk_profile_id: int):
        try:
            res = await self._client.put(
                f"{self._base_url}/{id}/desired_desk_profile",
                data=str(desired_desk_profile_id),
            )
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
