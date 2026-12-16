import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class UserAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/user"
        self._client = client

    async def me(self) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/me")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
