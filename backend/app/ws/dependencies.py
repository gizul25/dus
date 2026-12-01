# To prevent reloading monitoring anything outside /ws directory, and to contain all dependencies inside /ws folder,
# this file is copied directly into /ws folder. Ideally, this should be simple wrapper to call auth service.

# Also, it is modified to work with WebSockets.

import os
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Cookie, Depends, WebSocketException, Request, WebSocket, status

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"


def get_current_user_ws(websocket: WebSocket, access_token: str | None = Cookie(default=None)):
    if access_token is None:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION, "Not authenticated")

    try:
        token_payload = jwt.decode(access_token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub", "mode"]})
    except InvalidTokenError:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION, "Invalid token")

    user_id = token_payload["sub"]
    login_mode = token_payload["mode"]

    if not isinstance(user_id, str) or login_mode not in ("user", "admin"):
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION, "Invalid token")

    db = websocket.app.db
    user = db["users"].find_one({"_id": user_id})

    if user is None:
        raise WebSocketException(status.WS_1008_POLICY_VIOLATION, "User not found")

    websocket.state.login_mode = login_mode
    return user
