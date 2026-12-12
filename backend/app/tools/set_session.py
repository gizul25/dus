import asyncio
from pprint import pprint

import httpx
from api import AuthAPI, DeskSessionAPI


# TODO: API gets blocked sometimes, after it would be running for awhile, sometimes 502
async def run():
    http_client = httpx.AsyncClient()
    auth_api = AuthAPI("http://nginx:8080/api", http_client)

    admin_token = await auth_api.login(
        {"email": "admin@example.com", "password": "admin123", "mode": "admin"}
    )
    user_token = await auth_api.login(
        {"email": "user@example.com", "password": "test123", "mode": "user"}
    )
    print(f"admin_token: {admin_token}")
    print(f"user_token: {user_token}")
    admin_client = httpx.AsyncClient()
    admin_client.cookies["access_token"] = admin_token
    user_client = httpx.AsyncClient()
    user_client.cookies["access_token"] = user_token

    admin_desk_session_api = DeskSessionAPI("http://nginx:8080/api", admin_client)
    user_desk_session_api = DeskSessionAPI("http://nginx:8080/api", user_client)

    sessions = await admin_desk_session_api.list_sessions()
    pprint(sessions)

    session = await user_desk_session_api.check_in(
        "3f457c7f-5d52-4767-89a9-459ed8a8ef5f"
    )
    pprint(session)

    sessions = await admin_desk_session_api.list_sessions()
    pprint(sessions)


asyncio.run(run())
