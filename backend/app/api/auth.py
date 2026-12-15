import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class MissingAccessTokenException(Exception):
    def __init__(self):
        super().__init__("Access token missing from login request.")


class AuthAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/auth"
        self._client = client

    async def login(self, login_request: dict) -> dict:
        try:
            res = await self._client.post(f"{self._base_url}/login", json=login_request)
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            if not "access_token" in res.cookies:
                raise MissingAccessTokenException

            return res.cookies["access_token"]
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
