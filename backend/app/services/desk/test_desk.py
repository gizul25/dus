import logging
import os
from unittest.mock import AsyncMock, Mock, call

import debugpy
import pytest
from argon2 import PasswordHasher
from pymongo import MongoClient

from . import height_control
from .height_control import (
    DeskHeightOutOfBounds,
    DeskNotFoundException,
    HeightControl,
    HeightControlIntegration,
)

# Request to move manually desk from 1000 to 900
# Request to move manually desk from 1000 to 900, but desk moves


# State:
# - Physical desk height (updated every 5s, notified)
# - Pending user action (hidden, notified)
#    - Like user clicking to change a profile -> desired_profile, desired_desk_height
#    - User using physical buttons -> physical desk height changes, but also intention (cancel, but not sure if it's detectable)
#      - If not detectable, either desired height gets ignored by API and we get no updates = will not update, or user physical inputs do nothing.
#      - Can try reading "expected" velocity, but it is problematic, and collisions or heavy objects on top might cause issues
#    - User using the slider to change desired height -> desk_profile = null, desired_desk_height
# - Desired desk height (always clear, notified)
# Actions:
# - Set new profile
# - Automatic profile changing sets new desired profile

# Variable: desired_desk_height_mm
# Variable: is_height_autocorrection_enabled (is cleared desired desk height same)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


def debug():
    debugpy.listen(("0.0.0.0", 5678))
    debugpy.wait_for_client()


@pytest.fixture
def db():
    with MongoClient(os.environ["MONGODB_URL"]) as mongo:
        mongo.drop_database("testdb")
        yield mongo["testdb"]


@pytest.fixture
def test_setup(db):
    db.desks.insert_one(
        {
            "_id": "desk1",
            "name": "name_desk",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
            "desired_desk_height_mm": None,
            "current_desk_profile_id": None,
            "desired_desk_profile_id": None,
        }
    )

    integration = HeightControlIntegration()
    hc = HeightControl(db, integration)

    return db, integration, hc


@pytest.fixture
def test_admin(db):
    password = "test123"
    user = {
        "_id": "test-admin",
        "first_name": "Testing",
        "last_name": "Admin",
        "email": "admin@example.com",
        "password": PasswordHasher().hash(password),
        "role": "admin",
    }
    db["users"].insert_one(user)
    return user


@pytest.mark.anyio
async def test_login_as_admin(client, test_admin):
    response = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "test123", "mode": "admin"},
    )
    assert response.status_code == 200
    response = await client.get("/desks/")
    assert response.status_code == 200
    assert response.json() == []


# TODO: reintroduce once auth is back up
# @pytest.mark.anyio
# async def test_login_no_admin_fail(client):
#     response = await client.get("/desks/")
#     assert response.status_code == 401


# This is a bit interesting, as any additional out of spec fields are ignored. This means `_id` is ignored, and previous design had `_id` available in POST request.
@pytest.mark.anyio
async def test_desk_post_specified_id(client, test_admin):
    await test_login_as_admin(client, test_admin)
    response = await client.post(
        "/desks/",
        json={
            "_id": "123123123",
            "unknown_field": "abcdef123456!@#$%",
            "name": "desk1",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 201
    desk_id = response.json()
    assert desk_id != "123123123"


@pytest.mark.anyio
async def test_desk_post_no_id(client, test_admin):
    await test_login_as_admin(client, test_admin)
    response = await client.get("/desks/")
    assert response.status_code == 200
    assert response.json() == []

    response = await client.post(
        "/desks/",
        json={
            "_id": "123123123",
            "name": "desk1",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 201
    desk_id = response.json()
    assert desk_id != ""

    response = await client.get("/desks/")
    assert response.status_code == 200
    assert len(response.json()) == 1


@pytest.mark.anyio
async def test_desk_invalid_post(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.post("/desks/", json={"_id": "123123123"})
    print(response.text)
    assert response.status_code == 422


@pytest.mark.anyio
async def test_desk_invalid_post_empty(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.post("/desks/", json={})
    print(response.text)
    assert response.status_code == 422


@pytest.mark.anyio
async def test_desk_delete(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.post(
        "/desks/",
        json={
            "name": "desk_woody",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 201
    desk_id = response.json()
    assert desk_id != ""

    response = await client.get("/desks/")
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = await client.delete(f"/desks/{desk_id}")
    print(response.text)
    assert response.status_code == 204

    response = await client.get("/desks/")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.anyio
async def test_desk_delete_fail(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.delete("/desks/123123123")
    print(response.text)
    assert response.status_code == 404

    response = await client.get("/desks/")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.anyio
async def test_height_control_get_desk(test_setup):
    db, integration, hc = test_setup

    desk = await hc.get_desk("desk1")
    assert desk.id == "desk1"

    with pytest.raises(DeskNotFoundException) as _:
        desk = await hc.get_desk("desk-no")


@pytest.mark.anyio
async def test_desk_put(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.post(
        "/desks/",
        json={
            "name": "desk1",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 201
    desk_id = response.json()
    assert desk_id != ""

    response = await client.get(f"/desks/{desk_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "desk1"

    # Needs to be full properties, as it replaces
    response = await client.put(
        f"/desks/{desk_id}",
        json={
            "name": "desknew",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 200
    assert response.json()["name"] == "desknew"


@pytest.mark.anyio
async def test_desk_put_fail(client, test_admin):
    await test_login_as_admin(client, test_admin)

    response = await client.post(
        "/desks/",
        json={
            "name": "desk1",
            "desk_rest_id": "1-2-3-4",
            "min_height_mm": 0,
            "max_height_mm": 2000,
            "desk_category_id": "cat1",
        },
    )
    print(response.text)
    assert response.status_code == 201
    desk_id = response.json()
    assert desk_id != ""

    response = await client.get(f"/desks/{desk_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "desk1"

    response = await client.put(
        f"/desks/{desk_id}",
        json={
            "name": "desknew",
        },
    )
    print(response.text)
    assert response.status_code == 422

    response = await client.get(f"/desks/{desk_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "desk1"


@pytest.mark.anyio
async def test_height_control_height_set(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, 120)
    integration.set_desk_height.assert_called_once_with("desk1", 120)
    integration.send_event.assert_called_once_with(
        "desk_desired_desk_height_updated", "desk1", "120"
    )

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == 120


@pytest.mark.anyio
async def test_height_control_height_set_invalid(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    with pytest.raises(DeskHeightOutOfBounds) as _:
        await hc.set_desk_desired_height(desk, 5000)
    integration.set_desk_height.assert_not_called()
    integration.send_event.assert_not_called()

    desk_db = db.desks.find_one({"_id": "desk1"})
    assert desk_db["desired_desk_height_mm"] == None

    with pytest.raises(DeskHeightOutOfBounds) as _:
        await hc.set_desk_desired_height(desk, -30)
    integration.set_desk_height.assert_not_called()
    integration.send_event.assert_not_called()

    desk_db = db.desks.find_one({"_id": "desk1"})
    assert desk_db["desired_desk_height_mm"] == None

    with pytest.raises(DeskHeightOutOfBounds) as _:
        await hc.set_desk_desired_height(desk, 2001)
    integration.set_desk_height.assert_not_called()
    integration.send_event.assert_not_called()

    desk_db = db.desks.find_one({"_id": "desk1"})
    assert desk_db["desired_desk_height_mm"] == None

    await hc.set_desk_desired_height(desk, 2000)
    integration.set_desk_height.assert_called_once_with("desk1", 2000)
    integration.send_event.assert_called_once_with(
        "desk_desired_desk_height_updated", "desk1", "2000"
    )

    desk_db = db.desks.find_one({"_id": "desk1"})
    assert desk_db["desired_desk_height_mm"] == 2000


@pytest.mark.anyio
async def test_height_control_height_repeated_set_once(test_setup, monkeypatch):
    db, integration, hc = test_setup

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", False)

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, 120)
    integration.set_desk_height.assert_called_once_with("desk1", 120)
    integration.send_event.assert_called_once_with(
        "desk_desired_desk_height_updated", "desk1", "120"
    )

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == 120


@pytest.mark.anyio
async def test_height_control_height_repeated_force(test_setup, monkeypatch):
    db, integration, hc = test_setup

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, 120)
    assert integration.set_desk_height.call_count == 3
    integration.send_event.assert_called_once_with(
        "desk_desired_desk_height_updated", "desk1", "120"
    )

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == 120


@pytest.mark.anyio
async def test_height_control_height_none(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, None)
    integration.set_desk_height.assert_not_called()
    # Initial value is already None
    integration.send_event.assert_not_called()

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == None


@pytest.mark.anyio
async def test_height_control_height_none_once(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, None)
    assert integration.set_desk_height.call_count == 1
    assert integration.send_event.call_count == 2

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == None


@pytest.mark.anyio
async def test_height_control_height_none_multi(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, None)
    await hc.set_desk_desired_height(desk, None)
    await hc.set_desk_desired_height(desk, 120)
    await hc.set_desk_desired_height(desk, None)
    assert integration.set_desk_height.call_count == 2
    assert integration.send_event.call_count == 4

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == None


@pytest.mark.anyio
async def test_height_control_profile_set(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desired_desk_profile("desk1", "dp1")
    integration.set_desk_height.assert_called_once_with("desk1", 1100)
    integration.get_desk_profile_height.assert_called_once_with("dp1")
    integration.send_event.assert_has_calls(
        [
            call("desk_desired_desk_height_updated", "desk1", "1100"),
            call("desk_desired_desk_profile_updated", "desk1", "dp1"),
        ]
    )

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == 1100
    assert desk["desired_desk_profile_id"] == "dp1"
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_profile_invalid(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(
        side_effect=Exception("Server error")
    )
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    with pytest.raises(Exception) as exc_info:
        await hc.set_desired_desk_profile("desk1", "")
    assert "Server error" in str(exc_info)
    integration.set_desk_height.assert_not_called()

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_profile_multi(test_setup):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.set_desired_desk_profile("desk1", "dp1")
    integration.set_desk_height.assert_called_once_with("desk1", 1100)
    integration.get_desk_profile_height.assert_has_calls([call("dp1")] * 3)
    integration.send_event.assert_has_calls(
        [
            call("desk_desired_desk_height_updated", "desk1", "1100"),
            call("desk_desired_desk_profile_updated", "desk1", "dp1"),
        ]
    )

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == 1100
    assert desk["desired_desk_profile_id"] == "dp1"
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_no_desired(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    await hc.on_desk_height_changed("desk1", 1100)

    assert integration.set_desk_height.call_count == 0

    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_with_desired(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desk_desired_height(desk, 1100)
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    # On this event, height control will not set height further
    await hc.on_desk_height_changed("desk1", 1100)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_with_desired_changing(
    test_setup, monkeypatch
):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desk_desired_height(desk, 1100)
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    # On this event, height control will not set height further
    await hc.on_desk_height_changed("desk1", 1100)
    await hc.on_desk_height_changed("desk1", 1095)
    await hc.on_desk_height_changed("desk1", 1092)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_with_desired_tolerance(
    test_setup, monkeypatch
):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desk_desired_height(desk, 1100)
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    # On this event, height control will not set height further
    await hc.on_desk_height_changed("desk1", 1095)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_with_desired_tolerance2(
    test_setup, monkeypatch
):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desk_desired_height(desk, 1100)
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    await hc.on_desk_height_changed("desk1", 1094)
    await hc.on_desk_height_changed("desk1", 1090)
    await hc.on_desk_height_changed("desk1", 1097)

    assert integration.set_desk_height.call_count == 5

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_with_desired_stopped(
    test_setup, monkeypatch
):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desk_desired_height(desk, 1100)
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1065)
    await hc.set_desk_desired_height(desk, None)
    await hc.on_desk_height_changed("desk1", 1075)
    await hc.on_desk_height_changed("desk1", 1085)
    await hc.on_desk_height_changed("desk1", 1095)
    await hc.on_desk_height_changed("desk1", 1100)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_profile_desired(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    await hc.on_desk_height_changed("desk1", 1100)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == "dp1"


@pytest.mark.anyio
async def test_height_control_height_changed_profile_changing(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)

    await hc.on_desk_height_changed("desk1", 1100)
    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["current_desk_profile_id"] == "dp1"

    await hc.on_desk_height_changed("desk1", 1095)
    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["current_desk_profile_id"] == "dp1"

    await hc.on_desk_height_changed("desk1", 1092)
    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["current_desk_profile_id"] == None

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None


@pytest.mark.anyio
async def test_height_control_height_changed_profile_tolerance(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1075)
    # On this event, height control will not set height further
    await hc.on_desk_height_changed("desk1", 1095)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == "dp1"


@pytest.mark.anyio
async def test_height_control_height_changed_profile_stopped(test_setup, monkeypatch):
    db, integration, hc = test_setup

    integration.set_desk_height = AsyncMock()
    integration.get_desk_profile_height = AsyncMock(return_value=1100)
    integration.send_event = AsyncMock()
    desk = await hc.get_desk("desk1")

    monkeypatch.setattr(height_control, "FORCE_HEIGHT_API_UPDATES", True)

    await hc.set_desired_desk_profile("desk1", "dp1")
    await hc.on_desk_height_changed("desk1", 1050)
    await hc.on_desk_height_changed("desk1", 1065)
    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_profile_id"] == "dp1"

    desk = await hc.get_desk("desk1")
    await hc.set_desk_desired_height(desk, None)
    desk = db.desks.find_one({"_id": "desk1"})
    assert desk["desired_desk_profile_id"] == None

    await hc.on_desk_height_changed("desk1", 1075)
    await hc.on_desk_height_changed("desk1", 1085)
    await hc.on_desk_height_changed("desk1", 1095)
    await hc.on_desk_height_changed("desk1", 1100)

    assert integration.set_desk_height.call_count == 3

    desk = db.desks.find_one({"_id": "desk1"})
    # After height control reached the target, desired desk height resets
    assert desk["desired_desk_height_mm"] == None
    assert desk["desired_desk_profile_id"] == None
    assert desk["current_desk_profile_id"] == None
