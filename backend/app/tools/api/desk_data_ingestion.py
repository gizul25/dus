import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class DeskDataIngestionAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = f"{hostname}/desk-data-ingestion"
        self._client = client

    async def get_latest_realtime_desk_data(self, id: str) -> dict:
        try:
            res = await self._client.get(f"{self._base_url}/{id}/realtime/latest")
            if res.status_code != 200:
                raise InvalidAPIResponseException(res, 200)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
