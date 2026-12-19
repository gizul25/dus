import logging
import uuid

from typing import List, Literal
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Body, Depends, Request, HTTPException, status, Optional
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from ...dependencies import get_current_admin, get_current_user
#from ..desk_sessions import get_open_session_for_user
from . import auth

logger = logging.getLogger(__name__)
ph = auth.ph
SessionStatus = Literal["online", "away", "do not disturb", "offline"]

router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={404: {"description": "Not found"}},
)

class User(BaseModel):
    id: str = Field(alias="_id")
    first_name: str = Field(...)
    last_name: str = Field(...)
    email: str = Field(...)
    role: str = Field(...)

class UserCreate(BaseModel):
    id: str = Field(default_factory=uuid.uuid4, alias="_id")
    first_name: str
    last_name: str 
    email: str
    password: str
    role: Literal["user", "admin"] = "user"

class UserUpdate(BaseModel):
    first_name: Optional[str]
    last_name: Optional[str]
    email: Optional[str]
    role: str

class UserProfile(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: str
    role: Literal["user", "admin"]
    mode: Literal["user", "admin"]

class ChangePassword(BaseModel):
    current_password: str
    new_password: str

# NORMAL USER
@router.get("/me", response_model=UserProfile)
def get_me(request: Request, current_user: dict = Depends(get_current_user)):
    #session = get_open_session_for_user(request.app.db, str(current_user["_id"]))

    return UserProfile(
        id=str(current_user["_id"]),
        first_name=current_user["first_name"],
        last_name=current_user["last_name"],
        email=current_user["email"],
        role=current_user["role"],
        mode=request.state.login_mode
    )

@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(passwords: ChangePassword, request: Request, current_user: dict = Depends(get_current_user)):
    try: 
        ph.verify(current_user["password"], passwords.current_password)
    except VerifyMismatchError:
        raise HTTPException(status_code=401, detail="Incorrect password")

    new_password_hash = ph.hash(passwords.new_password)
    result = request.app.db.users.update_one(
        {"_id": current_user["_id"]},
        {"$set": {"password": new_password_hash}},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User not found")


# ADMIN
@router.get("/", response_model=List[User])
def get_users(request: Request, current_user: dict = Depends(get_current_admin)):
    col = request.app.db.users
    users = list(col.find(limit=100))
    return users

@router.get("/{id}", response_model=User)
def get_user(id: str, request: Request, current_user: dict = Depends(get_current_admin)):
    col = request.app.db.users
    user = col.find_one({"_id": id})
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID {id} not found")
    return user

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=str)
def create_user(request: Request, current_user: dict = Depends(get_current_admin), user: UserCreate = Body(...)):
    col = request.app.db.users
    hashed_password = ph.hash(user.password)
    user = jsonable_encoder(user)
    user["password"] = hashed_password
    try:
        new_user = col.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    return new_user.inserted_id

@router.put("/{id}", response_model=User)
def update_user(id: str, request: Request, current_user: dict = Depends(get_current_admin), user: UserUpdate = Body(...)):
    user = jsonable_encoder(user)
    col = request.app.db.users
    update_result = col.update_one(
        {"_id": id}, {"$set": user}
    )

    if update_result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID {id} not found")

    existing_user = col.find_one({"_id": id})
    if existing_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID {id} not found")
    
    return existing_user

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(id: str, request: Request, current_user: dict = Depends(get_current_admin)):
    col = request.app.db.users
    delete_result = col.delete_one({"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"User with ID {id} not found")

