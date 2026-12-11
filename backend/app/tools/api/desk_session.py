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
    ) -> dict:
        try:
            params = {}
            if offset is not None:
                params['offset'] = offset
            if limit is not None:
                params['limit'] = limit
            
            res = await self._client.get(
                f"{self._base_url}/", params=params
            )
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
