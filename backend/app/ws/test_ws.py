import os
import pytest
import httpx
from websockets.sync.client import connect
from .connection_manager import WebsocketEntity

BACKEND_HOSTNAME = "http://backend:8000"
WS_URL = "ws://nginx:8080/ws"

@pytest.mark.anyio
async def test_websocket_no_auth_connect_fail():
    websocket = connect(WS_URL)
    assert websocket == None

@pytest.mark.anyio
async def test_websocket_auth_connect():
    response = httpx.post(
        f"{BACKEND_HOSTNAME}/auth/login",
        json={"email": "user@example.com", "password": "test123", "mode": "user"}
    )
    assert response.status_code == 200
    access_token = response.cookies['access_token']
    print(access_token)
    
    ws_headers = {
        'Cookie': f'access_token={access_token}'
    }
    websocket = connect(WS_URL, additional_headers=ws_headers)
    websocket.send("Hello world!")