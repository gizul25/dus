import asyncio
from pprint import pprint

import httpx
from api import AuthAPI, DeskDataIngestionAPI, DeskProfileAPI, DeskSessionAPI, DeskAPI


# TODO: API gets blocked sometimes, after it would be running for awhile, sometimes 502
async def run():
    http_client = httpx.AsyncClient()
    auth_api = AuthAPI("http://nginx:8080/api", http_client)

    admin_token = await auth_api.login(
        {"email": "admin@example.com", "password": "admin123", "mode": "admin"}
    )
    user_token = await auth_api.login(
        {"email": "admin@example.com", "password": "admin123", "mode": "user"}
    )
    print(f"admin_token: {admin_token}")
    print(f"user_token: {user_token}")
    admin_client = httpx.AsyncClient()
    admin_client.cookies["access_token"] = admin_token
    user_client = httpx.AsyncClient()
    user_client.cookies["access_token"] = user_token

    admin_desk_session_api = DeskSessionAPI("http://nginx:8080/api", admin_client)
    user_desk_session_api = DeskSessionAPI("http://nginx:8080/api", user_client)
    desk_data_ingestion_api = DeskDataIngestionAPI("http://nginx:8080/api", user_client)
    desk_profile_api = DeskProfileAPI("http://nginx:8080/api", user_client)
    desk_api = DeskAPI("http://nginx:8080/api", admin_client)

    # desk_profiles = await desk_profile_api.get_desk_profiles()
    # pprint(desk_profiles)

    # await desk_profile_api.create_desk_profile({
    #     "name": "Standing",
    #     "desk_height_mm": 1050,
    # })

    # await desk_profile_api.create_desk_profile({
    #     "name": "Sitting",
    #     "desk_height_mm": 680,
    # })

    # await desk_profile_api.create_desk_profile({
    #     "name": "Reading",
    #     "desk_height_mm": 720,
    # })

    # await desk_profile_api.create_desk_profile({
    #     "name": "Meeting",
    #     "desk_height_mm": 800,
    # })

    # desk_profiles = await desk_profile_api.get_desk_profiles()
    # pprint(desk_profiles)

    sessions = await admin_desk_session_api.list_sessions()
    pprint(sessions)

    session = await user_desk_session_api.check_in(
        "45cd216d-9eab-4e29-b354-4d5f6640016b"
    )
    pprint(session)

    sessions = await admin_desk_session_api.list_sessions()
    pprint(sessions)

    # latest_realtime_data = await desk_data_ingestion_api.get_latest_realtime_desk_data("3f457c7f-5d52-4767-89a9-459ed8a8ef5f")
    # print('latest_realtime_data', latest_realtime_data)

    # desk = await desk_api.get_desk("3f457c7f-5d52-4767-89a9-459ed8a8ef5f")
    # pprint(desk)

    # new_desk_id = await desk_api.create_desk(
    #     {
    #         "name": "Example desk",
    #         "desk_rest_id": "1-2-3-4",
    #         "min_height_mm": 700,
    #         "max_height_mm": 1200,
    #         "desk_category_id": "1",
    #     }
    # )
    # # await desk_api.set_desired_desk_height(new_desk_id, 1000)
    # print('running first')
    # await desk_api.update_desk(
    #     new_desk_id,
    #     {
    #         "name": "Example desk",
    #         "desk_rest_id": "1-2-3-4",
    #         "min_height_mm": 900,
    #         "max_height_mm": 1200,
    #         "desk_category_id": "1",
    #     }
    # )
    # print('completed first')
    # print('running second')
    # await desk_api.update_desk(
    #     new_desk_id,
    #     {
    #         "name": "Example desk",
    #         "desk_rest_id": "1-2-3-4",
    #         "min_height_mm": 900,
    #         "max_height_mm": 1200,
    #         "desk_category_id": "1",
    #     }
    # )
    # print('completed second')


asyncio.run(run())
