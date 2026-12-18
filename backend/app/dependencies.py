import os
import secrets
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Cookie, Depends, HTTPException, Request, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .service_auth import verify_service_token
from .tools.generate_service_keys import load_keys

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = "HS256"
service_bearer = HTTPBearer ()

def get_current_user(request: Request, access_token: str | None = Cookie(default=None)):
    if access_token is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    try:
        token_payload = jwt.decode(access_token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub", "mode"]})
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = token_payload["sub"]
    login_mode = token_payload["mode"]

    if not isinstance(user_id, str) or login_mode not in ("user", "admin"):
        raise HTTPException(status_code=401, detail="Invalid token")

    db = request.app.db
    user = db["users"].find_one({"_id": user_id})

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    request.state.login_mode = login_mode
    return user

def get_current_admin(request: Request, current_user: dict = Depends(get_current_user)):
    if current_user.get("role") != "admin" or request.state.login_mode != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    return current_user

def get_service(expected_issuer: str, expected_audience: str):
    def verify_service(credentials: HTTPAuthorizationCredentials = Depends(service_bearer)):
        token = credentials.credentials
        _, public_key = load_keys(expected_issuer)
        payload = verify_service_token(token, public_key, expected_issuer=expected_issuer, expected_audience=expected_audience)
        return payload

    return verify_service
