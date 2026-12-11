import asyncio
from pprint import pprint

import httpx
from api import AuthAPI, DeskSessionAPI

http_client = httpx.AsyncClient()
auth_api = AuthAPI("http://nginx:8080/api", http_client)
# auth_api = AuthAPI("http://backend0:8000", http_client)


# TODO: API gets blocked sometimes, after it would be running for awhile, sometimes 502
async def run():
    access_token = await auth_api.login(
        {"email": "admin@example.com", "password": "admin123", "mode": "admin"}
    )
    print(access_token)
    http_client.cookies["access_token"] = access_token
    desk_session_api = DeskSessionAPI("http://nginx:8080/api", http_client)

    sessions = await desk_session_api.list_sessions()
    pprint(sessions)


asyncio.run(run())
