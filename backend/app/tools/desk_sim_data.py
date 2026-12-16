import asyncio
import os
from pprint import pprint

import httpx


async def run():
    http_client = httpx.AsyncClient(timeout=3)
    desk_rest_api_url = os.environ["DESK_REST_API_URL"]
    desk_rest_api_key = os.environ["DESK_REST_API_KEY"]
    res = await http_client.get(
        f"{desk_rest_api_url}/{desk_rest_api_key}/desks",
    )
    data = res.json()
    pprint(data)


asyncio.run(run())
