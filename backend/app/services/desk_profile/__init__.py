import uuid
import json

from fastapi import APIRouter, Request, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from ...dependencies import get_current_user
from fastapi.concurrency import run_in_threadpool

router = APIRouter(prefix="/desk-profiles", tags=["desk_profile"])

class DeskProfile(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    name: str = Field(..., min_length=1)
    desk_height_mm: int = Field(..., gt=0)

class DeskProfileCreate(BaseModel):
    name: str = Field(..., min_length=1)
    desk_height_mm: int = Field(..., gt=0)

class DeskProfileUpdate(BaseModel):
    name: str = Field(..., min_length=1)
    desk_height_mm: int = Field(..., gt=0)

@router.get("/", response_model=list[DeskProfile])
def get_desk_profiles(request: Request, current_user: dict = Depends(get_current_user), offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=100)):
    col = request.app.db.desk_profiles
    desk = col.find({"user_id": current_user["_id"]}).sort("_id", 1).skip(offset).limit(limit)
    desks = list(desk)
    return desks

@router.get("/{profile_id}", response_model=DeskProfile)
def get_desk_profile(profile_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    col = request.app.db.desk_profiles
    desk = col.find_one({"_id": profile_id, "user_id": current_user["_id"]})

    if desk is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return desk

@router.post("/", status_code=201, response_model=str)
async def create_desk_profile(request: Request, profile: DeskProfileCreate, current_user: dict = Depends(get_current_user)):
    col = request.app.db.desk_profiles

    document = {
        "_id": str(uuid.uuid4()),
        "user_id": current_user["_id"],
        "name": profile.name,
        "desk_height_mm": profile.desk_height_mm,
    }

    await run_in_threadpool(col.insert_one, document)
    await publish_profile_event(
        request,
        "desk_profile_created",
        document["_id"],
        document["_id"]
    )

    return document["_id"]


@router.put("/{profile_id}", response_model=DeskProfile)
async def update_desk_profile(profile_id: str, request: Request, profile: DeskProfileUpdate, current_user: dict = Depends(get_current_user)):
    col = request.app.db.desk_profiles
    query = {"_id": profile_id, "user_id": current_user["_id"]}
    desk = await run_in_threadpool(col.find_one, query)

    if desk is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    await run_in_threadpool(
        col.update_one,
        query,
        {"$set": {"name": profile.name, "desk_height_mm": profile.desk_height_mm}}
    )
    desk_updated = await run_in_threadpool(col.find_one, query)

    event = {
        "id": profile_id,
        "old_profile": desk,
        "new_profile": desk_updated
    }

    await publish_profile_event(
        request,
        "desk_profile_updated",
        profile_id,
        event
    )
    return desk_updated

@router.delete("/{profile_id}", status_code=204)
async def delete_desk_profile(profile_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    col = request.app.db.desk_profiles
    desk = await run_in_threadpool(
        col.find_one,
        {"_id": profile_id, "user_id": current_user["_id"]}
    )

    if desk is None:
        raise HTTPException(status_code=404, detail="Profile not found")

    result = await run_in_threadpool(
        col.delete_one,
        {"_id": profile_id, "user_id": current_user["_id"]}
    )

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Profile not found")

    await publish_profile_event(
        request,
        "desk_profile_deleted",
        profile_id,
        profile_id
    )

async def publish_profile_event(request: Request, topic: str, profile_id: str, payload: str | dict):
    key = profile_id.encode("utf-8")
    if isinstance(payload, dict):
        value = json.dumps(payload).encode("utf-8")
    else:
        value = payload.encode("utf-8")

    await request.app.producer.send(
        topic,
        key=key,
        value=value
    )