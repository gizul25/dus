import sys

sys.path.append("/app/backend")

import asyncio
from pprint import pprint

import httpx

from app.api import (
    AuthAPI,
    DeskAPI,
    DeskDataIngestionAPI,
    DeskProfileAPI,
    DeskSessionAPI,
    HealthReminderAPI,
    UserAPI,
)


class Script:
    async def init(self):
        self.http_client = httpx.AsyncClient()
        self.auth_api = AuthAPI("http://nginx:8080/api", self.http_client)

        admin_token = await self.auth_api.login(
            {"email": "admin@example.com", "password": "admin123", "mode": "admin"}
        )
        user_token = await self.auth_api.login(
            {"email": "admin@example.com", "password": "admin123", "mode": "user"}
        )
        print(f"admin_token: {admin_token}")
        print(f"user_token: {user_token}")
        self.admin_client = httpx.AsyncClient()
        self.admin_client.cookies["access_token"] = admin_token
        self.user_client = httpx.AsyncClient()
        self.user_client.cookies["access_token"] = user_token

        self.admin_desk_session_api = DeskSessionAPI(
            "http://nginx:8080/api", self.admin_client
        )
        self.user_desk_session_api = DeskSessionAPI(
            "http://nginx:8080/api", self.user_client
        )
        self.desk_data_ingestion_api = DeskDataIngestionAPI(
            "http://nginx:8080/api", self.user_client
        )
        self.desk_profile_api = DeskProfileAPI(
            "http://nginx:8080/api", self.user_client
        )
        self.desk_api = DeskAPI("http://nginx:8080/api", self.admin_client)
        self.health_reminder_api = HealthReminderAPI(
            "http://nginx:8080/api", self.admin_client
        )
        self.user_api = UserAPI("http://nginx:8080/api", self.user_client)

    async def _desk_profiles_init(self):
        desk_profiles = await self.desk_profile_api.get_desk_profiles()
        pprint(desk_profiles)

        await self.desk_profile_api.create_desk_profile(
            {
                "name": "Standing",
                "desk_height_mm": 1050,
                "is_default": True,
            }
        )

        await self.desk_profile_api.create_desk_profile(
            {
                "name": "Sitting",
                "desk_height_mm": 680,
                "is_default": True,
            }
        )

        await self.desk_profile_api.create_desk_profile(
            {
                "name": "Reading",
                "desk_height_mm": 720,
            }
        )

        await self.desk_profile_api.create_desk_profile(
            {
                "name": "Meeting",
                "desk_height_mm": 800,
            }
        )

        desk_profiles = await self.desk_profile_api.get_desk_profiles()
        pprint(desk_profiles)

    async def _desk_checkin(self):
        sessions = await self.admin_desk_session_api.list_sessions()
        pprint(sessions)

        session = await self.user_desk_session_api.check_in(
            "4478666b-80a1-4d2e-8ed1-568ecc7ed5c2"
        )
        pprint(session)

        sessions = await self.admin_desk_session_api.list_sessions()
        pprint(sessions)

    async def _desk_data(self):
        latest_realtime_data = (
            await self.desk_data_ingestion_api.get_latest_realtime_desk_data(
                "3f457c7f-5d52-4767-89a9-459ed8a8ef5f"
            )
        )
        print("latest_realtime_data", latest_realtime_data)

        desk = await self.desk_api.get_desk("3f457c7f-5d52-4767-89a9-459ed8a8ef5f")
        pprint(desk)

    async def _desks_create(self):
        new_desk_id = await self.desk_api.create_desk(
            {
                "name": "Example desk",
                "desk_rest_id": "1-2-3-4",
                "min_height_mm": 700,
                "max_height_mm": 1200,
                "desk_category_id": "1",
            }
        )
        # await self.desk_api.set_desired_desk_height(new_desk_id, 1000)
        print("running first")
        await self.desk_api.update_desk(
            new_desk_id,
            {
                "name": "Example desk",
                "desk_rest_id": "1-2-3-4",
                "min_height_mm": 900,
                "max_height_mm": 1200,
                "desk_category_id": "1",
            },
        )
        print("completed first")
        print("running second")
        await self.desk_api.update_desk(
            new_desk_id,
            {
                "name": "Example desk",
                "desk_rest_id": "1-2-3-4",
                "min_height_mm": 900,
                "max_height_mm": 1200,
                "desk_category_id": "1",
            },
        )
        print("completed second")

    async def _health_preferences(self):
        preferences = await self.health_reminder_api.list_health_preferences()
        pprint(preferences)

        preferences = (
            await self.health_reminder_api.get_user_health_reminder_preferences()
        )
        pprint(preferences)

        me = await self.user_api.me()
        pprint(me)
        user_id = me["id"]

        preferences["main_sitting_profile_id"] = "31c310cf-b806-4d7d-9351-8c3a2df425c6"
        preferences["main_standing_profile_id"] = "d4653a6d-659f-47a9-82c7-f79bb027b7f3"
        res = await self.health_reminder_api.update_health_reminder_preferences_service(
            user_id, preferences
        )
        pprint(res)

        preferences = await self.health_reminder_api.list_health_preferences()
        pprint(preferences)

    async def _health_start(self):
        res = await self.health_reminder_api.create_health_reminder(
            {
                "session_id": "d22abd29-ad1d-4e79-b172-1346a94b8ceb",
                "desk_id": "15cbcbf9-fdce-48ff-843d-f8609e063870",
                "user_id": "admin-user",
            }
        )
        pprint(res)


async def run():
    script = Script()
    await script.init()
    

    # await script._desk_profiles_init()
    # await script._health_preferences()
    # await script._health_start()

    await script._desk_checkin()


asyncio.run(run())
