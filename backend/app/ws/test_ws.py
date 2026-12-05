import os
import pytest
import time
import httpx
from pymongo import MongoClient
from pymongo.database import Database
from websockets.sync.client import connect
from websockets.exceptions import InvalidStatus, ConnectionClosedOK
from .connection_manager import WebsocketEntity

BACKEND_HOSTNAME = "http://backend0:8000"
WS_HOSTNAME = "http://ws:7000"
WS_URL = "ws://nginx:8080/ws"

# TODO: ideally, it would be great to test kafka events too

@pytest.fixture
def db():
    # this connects to a live running instance, so it needs to access app database
    with MongoClient(os.environ["MONGODB_URL"]) as mongo:
        yield mongo["appdb"]

def ws_connect(db: Database):
    assert db.websockets.count_documents({}) == 0

    response = httpx.post(
        f"{BACKEND_HOSTNAME}/auth/login",
        json={"email": "user@example.com", "password": "test123", "mode": "user"}
    )
    assert response.status_code == 200
    access_token = response.cookies['access_token']
    
    ws_headers = {
        'Cookie': f'access_token={access_token}'
    }
    # Technically context managers could be used instead of legacy=True, but I prefer
    # smaller indentation nesting over automatic destructor/cleanup calling
    websocket = connect(WS_URL, additional_headers=ws_headers, legacy=True)

    assert db.websockets.count_documents({}) == 1
    return websocket

def ws_close(db: Database, websocket):
    websocket.close()
    # Test is flaky if not using delay. It is hard to know how quickly DB is going to be updated
    # after disconnecting
    time.sleep(0.1)
    assert db.websockets.count_documents({}) == 0

# TODO: consider design change, should server to client what connection id is
def get_connection_id(db: Database):
    return db.websockets.find_one({})['_id']

@pytest.mark.anyio
async def test_websocket_no_auth_connect_fail():
    with pytest.raises(InvalidStatus) as exc_info:
        websocket = connect(WS_URL)
    assert exc_info.value.response.status_code == 403

@pytest.mark.anyio
async def test_websocket_auth_connect(db: Database):
    websocket = ws_connect(db)
    websocket.send("Hello world!")

    ws_close(db, websocket)

@pytest.mark.anyio
async def test_websocket_get(db: Database):
    websocket = ws_connect(db)
    websocket.send("Hello world!")

    connection_id = get_connection_id(db)
    res = httpx.get(f'{WS_HOSTNAME}/{connection_id}')
    assert res.status_code == 200
    assert res.json()['user_id'] == 'test-user'

    ws_close(db, websocket)

@pytest.mark.anyio
async def test_websocket_get_fail(db: Database):
    res = httpx.get(f'{WS_HOSTNAME}/123123')
    assert res.status_code == 404

@pytest.mark.anyio
async def test_websocket_send(db: Database):
    websocket = ws_connect(db)
    websocket.send("Hello world!")

    connection_id = get_connection_id(db)
    # TODO: saw some issue with sending json=, currently only strings are supported,
    # would be nice to support json soon
    res = httpx.post(f'{WS_HOSTNAME}/{connection_id}', content="message")
    assert res.status_code == 204
    
    value = websocket.recv()
    assert value == 'message'

    ws_close(db, websocket)

@pytest.mark.anyio
async def test_websocket_send_fail(db: Database):
    res = httpx.post(f'{WS_HOSTNAME}/123123', content="message")
    assert res.status_code == 404

# TODO: multiple sessions testing, but for the time being, one connection
@pytest.mark.anyio
async def test_websocket_multicast(db: Database):
    websocket = ws_connect(db)
    websocket.send("Hello world!")

    connection_id = get_connection_id(db)
    res = httpx.post(f'{WS_HOSTNAME}/multicast/test-user', content="message")
    assert res.status_code == 204
    
    value = websocket.recv()
    assert value == 'message'

    ws_close(db, websocket)

@pytest.mark.anyio
async def test_websocket_multicast_fail(db: Database):
    res = httpx.post(f'{WS_HOSTNAME}/multicast/test-user', content="message")
    assert res.status_code == 404

@pytest.mark.anyio
async def test_websocket_delete(db: Database):
    websocket = ws_connect(db)
    websocket.send("Hello world!")

    connection_id = get_connection_id(db)
    res = httpx.delete(f'{WS_HOSTNAME}/{connection_id}')
    assert res.status_code == 204

    # wait for server state to update
    time.sleep(0.1)

    with pytest.raises(ConnectionClosedOK) as exc_info:
        websocket.recv()

@pytest.mark.anyio
async def test_websocket_delete_fail(db: Database):
    res = httpx.delete(f'{WS_HOSTNAME}/123123')
    assert res.status_code == 404