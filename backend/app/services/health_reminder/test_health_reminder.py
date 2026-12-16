import os
from unittest.mock import AsyncMock

import pytest
from pymongo.asynchronous.mongo_client import AsyncMongoClient

from .. import health_reminder


@pytest.fixture
async def db():
    async with AsyncMongoClient(os.environ["MONGODB_URL"]) as mongo:
        await mongo.drop_database("testdb")
        yield mongo["testdb"]


class DeskDataIngestionAPI:
    async def get_latest_realtime_desk_data(self, desk_id: str):
        pass


class MockApp:
    def __init__(self, db):
        self.db_async = db


@pytest.fixture
async def app(db):
    await db.health_preferences.insert_one(
        {
            "_id": "health_preferences1",
            "user_id": "user_id1",
            "is_enabled": True,
            "sit_duration": 30,
            "stand_duration": 20,
            "warning_duration_s": 10,
            "main_sitting_profile_id": "profile_sitting1",
            "main_standing_profile_id": "profile_standing1",
            "middle_desk_height_threshold": 850,
            "is_automatic": True,
        }
    )
    app = MockApp(db)
    return app


@pytest.mark.anyio
async def test_health_reminder_create(app, monkeypatch):
    health_reminder.determine_next_mode = AsyncMock(return_value="sit")
    health_reminder.create_timer = AsyncMock(return_value="timer1")
    await health_reminder.spawn_health_reminder(
        app, "session_id1", "user_id1", "desk_id1"
    )
    assert health_reminder.create_timer.call_count == 2
    reminder = await app.db_async.health_reminders.find_one({"user_id": "user_id1"})
    assert reminder["next_reminder_timer_id"] == "timer1"
    assert reminder["automatic_warning_timer_id"] == "timer1"


@pytest.mark.anyio
async def test_health_reminder_create_disabled(app, monkeypatch):
    health_reminder.determine_next_mode = AsyncMock(return_value="sit")
    health_reminder.create_timer = AsyncMock(return_value="timer1")
    await app.db_async.health_preferences.update_one(
        {"_id": "health_preferences1"}, {"$set": {"is_enabled": False}}
    )

    await health_reminder.spawn_health_reminder(
        app, "session_id1", "user_id1", "desk_id1"
    )
    assert health_reminder.create_timer.call_count == 0
    assert await app.db_async.health_reminders.count_documents({}) == 0


@pytest.mark.anyio
async def test_health_reminder_create_full(app, monkeypatch):
    health_reminder.determine_next_mode = AsyncMock(return_value="sit")
    health_reminder.create_timer = AsyncMock(return_value="timer1")
    health_reminder.delete_timer = AsyncMock()
    health_reminder.send_notification = AsyncMock()
    health_reminder.get_desk_session_desk_id = AsyncMock(return_value="desk_id1")
    health_reminder.get_profile_name = AsyncMock(return_value="desk_profile_name")
    health_reminder.desk_set_desired_profile = AsyncMock()

    await health_reminder.spawn_health_reminder(
        app, "session_id1", "user_id1", "desk_id1"
    )
    assert health_reminder.create_timer.call_count == 2
    reminder = await app.db_async.health_reminders.find_one({"user_id": "user_id1"})
    assert reminder["next_reminder_timer_id"] == "timer1"
    assert reminder["automatic_warning_timer_id"] == "timer1"

    reminder_data = await app.db_async.health_reminders.find_one({})
    reminder_id = reminder_data['_id']

    reminder = await health_reminder.db_get_reminder(
        app.db_async, reminder_id
    )
    print(reminder)
    await health_reminder.on_next_reminder_timer_triggered(app, reminder)
    assert health_reminder.send_notification.call_count == 1
    assert health_reminder.desk_set_desired_profile.call_count == 1
