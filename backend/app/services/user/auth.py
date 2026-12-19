from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt
from jwt.exceptions import InvalidTokenError
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Request, Response, status, Depends
from pydantic import BaseModel

from ...dependencies import JWT_SECRET, JWT_ALGORITHM, get_service

router = APIRouter(prefix="/auth", tags=["auth"])
ph = PasswordHasher()

class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False
    mode: Literal["user", "admin"] = "user"

class ValidateTokenRequest(BaseModel):
    token: str


def create_token(user_id: str, expiry_time: timedelta, mode: Literal["user", "admin"] = "user"):
    token_payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + expiry_time,
        "mode": mode,
    }
    return jwt.encode(token_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

@router.post("/login", status_code=status.HTTP_200_OK)
def login(credentials: LoginRequest, request: Request, response: Response):
    db = request.app.db
    user = db["users"].find_one({"email": credentials.email})

    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    try:
        ph.verify(user["password"], credentials.password)
    except VerifyMismatchError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if credentials.mode == "admin" and user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")

    if credentials.remember_me:
        expiry_time = timedelta(days=30)
    else:
        expiry_time = timedelta(hours=8)

    token = create_token(str(user["_id"]), expiry_time, mode=credentials.mode)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=int(expiry_time.total_seconds()),
        path="/",
    )
    return {"message": "Login successful"}

@router.post("/logout")
def logout_user(response: Response):
    response.delete_cookie(key="access_token", path="/", samesite="lax")
    return {"message": "Logout successful"}


@router.post("/validate")
def validate_token(credentials: ValidateTokenRequest, request: Request, service: dict = Depends(get_service("user_service"))):
    try:
        payload = jwt.decode(credentials.token, JWT_SECRET, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub", "mode"]})
    except InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user token")
    
    user_id = payload["sub"]
    login_mode = payload["mode"]

    if not isinstance(user_id, str) or login_mode not in ("user", "admin"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user token")

    user = request.app.db["users"].find_one({"_id": user_id})

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
        
    return {
        "user_id": user_id,
        "role": user.get("role"),
        "mode": login_mode
    }