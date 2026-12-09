import pytest
import os
from pymongo import MongoClient
from argon2 import PasswordHasher
from fastapi import FastAPI
from unittest.mock import AsyncMock
from app.services import desk_profile


@pytest.fixture
def test_user(client):
    user = {
        "_id": "test-user",
        "first_name": "Testing",
        "last_name": "User",
        "email": "user@example.com",
        "password": PasswordHasher().hash("test123"),
        "role": "user"
    }

    mongo_url = os.environ.get(
        "MONGODB_URL",
        "mongodb://root:password@localhost:27017/?authSource=admin"
    )

    with MongoClient(mongo_url) as mongo:
        mongo["testdb"]["users"].insert_one(user)

    return user


@pytest.fixture
def mock_kafka(monkeypatch):
    mock = AsyncMock()
    monkeypatch.setattr(desk_profile, "publish_profile_event", mock)
    return mock


@pytest.mark.anyio
async def test_get_profiles_unauthenticated(client):
    response = await client.get("/desk-profiles/")
    assert response.status_code == 401


@pytest.mark.anyio
async def test_get_user(client, test_user):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })

    assert response.status_code == 200

    response1 = await client.get("/desk-profiles/")
    assert response1.status_code == 200 and response1.json() == []


@pytest.mark.anyio
async def test_create_desk_profile(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })

    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Standing",
        "desk_height": 100
    })
    assert response1.status_code == 201

    profile_id = response1.json()
    response2 = await client.get(f"/desk-profiles/{profile_id}")
    assert response2.status_code == 200

    assert response2.json()["name"] == "Standing"
    assert response2.json()["desk_height"] == 100
    assert response2.json()["_id"] == profile_id


@pytest.mark.anyio
async def test_create_update_desk_profile(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })

    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    profile_id = response1.json()
    response2 = await client.put(f"/desk-profiles/{profile_id}", json={
        "name": "Standing",
        "desk_height": 1100
    })
    assert response2.status_code == 200

    assert response2.json()["name"] == "Standing"
    assert response2.json()["desk_height"] == 1100
    assert response2.json()["_id"] == profile_id

    response3 = await client.get(f"/desk-profiles/{profile_id}")
    assert response3.status_code == 200


@pytest.mark.anyio
async def test_delete_desk_profile(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })

    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    profile_id = response1.json()
    response2 = await client.delete(f"/desk-profiles/{profile_id}")
    assert response2.status_code == 204

    response3 = await client.get(f"/desk-profiles/{profile_id}")
    assert response3.status_code == 404


@pytest.mark.anyio
async def test_profile_not_found(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    profile_id = "Jack-Reacher"

    response = await client.get(f"/desk-profiles/{profile_id}")
    assert response.status_code == 404

    response1 = await client.put(f"/desk-profiles/{profile_id}", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 404

    response2 = await client.delete(f"/desk-profiles/{profile_id}")
    assert response2.status_code == 404


@pytest.mark.anyio
async def test_invalid_desk_profile(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "",
        "desk_height": 700
    })
    assert response1.status_code == 422

    response2 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": -100
    })
    assert response2.status_code == 422

    response3 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
    })
    assert response3.status_code == 422

    response4 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })

    assert response4.status_code == 201
    profile_id = response4.json()

    response4 = await client.put(f"/desk-profiles/{profile_id}", json={
        "name": "Standing",
    })
    assert response4.status_code == 422


@pytest.mark.anyio
async def test_desk_profile_pagination(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    response2 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 1100
    })
    assert response2.status_code == 201

    response3 = await client.post("/desk-profiles/", json={
        "name": "Work",
        "desk_height": 800
    })
    assert response3.status_code == 201

    response5 = await client.get("/desk-profiles/?offset=0&limit=2")
    assert len(response5.json()) == 2 and response5.status_code == 200

    response6 = await client.get("/desk-profiles/?offset=2&limit=2")
    assert len(response6.json()) == 1 and response6.status_code == 200

    response7 = await client.get("/desk-profiles/?offset=10&limit=2")
    assert len(response7.json()) == 0 and response7.status_code == 200

    response8 = await client.get("/desk-profiles/?offset=-1")
    assert response8.status_code == 422

    response9 = await client.get("/desk-profiles/?limit=0")
    assert response9.status_code == 422

    response10 = await client.get("/desk-profiles/?limit=101")
    assert response10.status_code == 422


@pytest.mark.anyio
async def test_repeated_deletion(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    profile_id = response1.json()

    response2 = await client.delete(f"/desk-profiles/{profile_id}")
    assert response2.status_code == 204

    response3 = await client.delete(f"/desk-profiles/{profile_id}")
    assert response3.status_code == 404


@pytest.mark.anyio
async def test_profile_ownership(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    profile_id = response1.json()

    user = {
        "_id": "test-user2",
        "first_name": "Testing",
        "last_name": "User",
        "email": "user2@example.com",
        "password": PasswordHasher().hash("test456"),
        "role": "user"
    }

    mongo_url = os.environ.get(
        "MONGODB_URL",
        "mongodb://root:password@localhost:27017/?authSource=admin"
    )

    with MongoClient(mongo_url) as mongo:
        mongo["testdb"]["users"].insert_one(user)

    response2 = await client.post("/auth/login", json={
        "email": "user2@example.com",
        "password": "test456"
    })
    assert response2.status_code == 200

    response3 = await client.get(f"/desk-profiles/{profile_id}")
    assert response3.status_code == 404

    response4 = await client.put(f"/desk-profiles/{profile_id}", json={
        "name": "Standing",
        "desk_height": 1100
    })
    assert response4.status_code == 404

    response5 = await client.delete(f"/desk-profiles/{profile_id}")
    assert response5.status_code == 404

    response6 = await client.get("/desk-profiles/")
    assert response6.status_code == 200 and response6.json() == []

    response7 = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response7.status_code == 200

    response8 = await client.get(f"/desk-profiles/{profile_id}")
    assert response8.status_code == 200
    assert response8.json()["name"] == "Sitting"
    assert response8.json()["desk_height"] == 700

@pytest.mark.anyio
async def test_kafka_events(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    response1 = await client.post("/desk-profiles/", json={
        "name": "Sitting",
        "desk_height": 700
    })
    assert response1.status_code == 201

    profile_id = response1.json()
    assert mock_kafka.await_count == 1

    args = mock_kafka.await_args.args
    assert args[1] == "desk_profile_created"
    assert args[2] == profile_id

    response2 = await client.put(f"/desk-profiles/{profile_id}", json={
        "name": "Standing",
        "desk_height": 1100
    })
    assert response2.status_code == 200
    assert mock_kafka.await_count == 2

    args = mock_kafka.await_args.args
    assert args[1] == "desk_profile_updated"
    assert args[2] == profile_id

    payload = args[3]

    assert payload["id"] == profile_id

    assert payload["old_profile"]["name"] == "Sitting"
    assert payload["old_profile"]["desk_height"] == 700

    assert payload["new_profile"]["name"] == "Standing"
    assert payload["new_profile"]["desk_height"] == 1100

@pytest.mark.anyio
async def test_kafka_failure(client, test_user, mock_kafka):
    response = await client.post("/auth/login", json={
        "email": "user@example.com",
        "password": "test123"
    })
    assert response.status_code == 200

    mock_kafka.side_effect = RuntimeError("Kafka unavailable")

    with pytest.raises(RuntimeError, match="Kafka unavailable"):
        await client.post("/desk-profiles/", json={
            "name": "Sitting",
            "desk_height": 700
        })