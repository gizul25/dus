import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class DeskProfileAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/desk-profiles"
        self._client = client

    async def get_desk_profiles(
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

    async def get_desk_profile(self, profile_id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/{profile_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_user_desk_profile(self, user_id: str, profile_id: str) -> dict:
        try:
            res = await self._client.get(
                f"{self._base_url}/user/{user_id}/{profile_id}"
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def get_any_desk_profile(self, profile_id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/any/{profile_id}")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_desk_profile(self, req: dict) -> str:
        try:
            res = await self._client.post(f"{self._base_url}/", json=req)
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_user_desk_profile(self, req: dict, user_id: str) -> str:
        try:
            res = await self._client.post(f"{self._base_url}/user/{user_id}", json=req)
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def update_desk_profile(self, profile_id: str, req: dict) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/{profile_id}", json=req)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def delete_desk_profile(self, profile_id: str):
        try:
            res = await self._client.delete(f"{self._base_url}/{profile_id}")
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
