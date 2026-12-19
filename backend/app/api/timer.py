import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException
from ..service_auth import ServiceAuth

logger = logging.getLogger(__name__)


class TimerAPI:
    def __init__(self, hostname: str, client: AsyncClient, auth: ServiceAuth):
        self._base_url = f"{hostname}/timer"
        self._client = client
        self._auth = auth

    async def get_timer(self, id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/{id}", auth=self._auth)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def create_timer(self, req: dict) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/", json=req, auth=self._auth)
            if res.status_code != 201:
                raise InvalidAPIResponseException(res, 201)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise

    async def delete_timer(self, id: str):
        try:
            res = await self._client.delete(f"{self._base_url}/{id}", auth=self._auth)
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
