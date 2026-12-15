import json
import logging

from httpx import AsyncClient, ReadTimeout

from .common import InvalidAPIResponseException

logger = logging.getLogger(__name__)


class WebsocketAPI:
    def __init__(self, hostname: str, client: AsyncClient):
        self._base_url = hostname
        self._client = client

    async def send_multicast_message_json(self, user_id: str, data: dict):
        msg = json.dumps(data)
        return await self.send_multicast_message_str(user_id, msg)

    async def send_multicast_message_str(self, user_id: str, msg: str):
        try:
            res = await self._client.post(
                f"{self._base_url}/multicast/{user_id}", data=msg
            )
            if res.status_code != 204:
                raise InvalidAPIResponseException(res, 204)
            return res.json()
        except ReadTimeout as e:
            logger.error(f"Read timeout on URL: {e.request.url}")
            raise
