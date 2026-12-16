from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from pymongo.database import Database

from ...dependencies import get_current_user

# TODO: use REST API for service separation
from ..desk_session.desk_sessions import (
    SessionStatus,
    get_all_session_of_user,
    get_open_session_for_user,
)

router = APIRouter(prefix="/infoboard", tags=["infoboard"])

Timeframe = Literal["today", "week", "month", "all"]


class MeResponse(BaseModel):
    user_id: str
    name: str
    standing_min: int
    sitting_min: int
    desk_id: str | None
    desk_name: str | None
    status: SessionStatus | None = None
    session_started_at: datetime | None = None


class DeskResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
    id: str = Field(alias="_id", serialization_alias="id")
    name: str
    occupied: bool
    time_used_min: float
    unique_users: int
    temperature: float
    humidity: float
    light: float
    errors: int
    warnings: int


def _timeframe_cutoff(timeframe: Timeframe) -> datetime | None:
    now = datetime.now(timezone.utc)
    if timeframe == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if timeframe == "week":
        return now - timedelta(days=7)
    if timeframe == "month":
        return now - timedelta(days=30)
    return None


def get_tatal_time(db: Database, user_id: str) -> int:
    now = datetime.now(timezone.utc)
    time = 0
    for a in get_all_session_of_user(db, user_id):
        finished = a["finished_at"]
        if finished is None:
            finished = now
        time += round(
            (finished.replace(tzinfo=None) - a["started_at"]).total_seconds() / 60.0
        )

    return time


@router.get("/me", response_model=MeResponse)
def get_my_stats(
    request: Request, current_user: dict = Depends(get_current_user)
) -> MeResponse:
    db = request.app.db
    user_id = str(current_user["_id"])

    open_session = get_open_session_for_user(db, user_id)

    desk_id = open_session["desk_id"] if open_session else None
    desk_name = None
    if desk_id is not None:
        desk = db.desks.find_one({"_id": desk_id})
        desk_name = desk["name"]

    return MeResponse(
        user_id=user_id,
        name=f"{current_user.get('first_name', '')} {current_user.get('last_name', '')}".strip(),
        standing_min=-1,  # missing profiles to display standing time.
        sitting_min=get_tatal_time(db, user_id),
        desk_id=desk_id,
        desk_name=desk_name,
        status=open_session["status"] if open_session else None,
        session_started_at=open_session["started_at"] if open_session else None,
    )


@router.get("/desks", response_model=list[DeskResponse])
def list_desk_stats(
    request: Request, timeframe: Timeframe = "today"
) -> list[DeskResponse]:
    db = request.app.db
    now = datetime.now(timezone.utc)
    cutoff = _timeframe_cutoff(timeframe)

    session_match: dict = {}
    if cutoff is not None:
        session_match["started_at"] = {"$gte": cutoff}

    session_pipeline = [
        {"$match": session_match},
        {
            "$addFields": {
                "duration_min": {
                    "$divide": [
                        {
                            "$subtract": [
                                {"$ifNull": ["$finished_at", now]},
                                "$started_at",
                            ]
                        },
                        60000,
                    ]
                }
            }
        },
        {
            "$group": {
                "_id": "$desk_id",
                "time_used_min": {"$sum": "$duration_min"},
                "unique_users_set": {"$addToSet": "$user_id"},
            }
        },
        {
            "$project": {
                "time_used_min": 1,
                "unique_users": {"$size": "$unique_users_set"},
            }
        },
    ]
    sessions_agg = {
        row["_id"]: row for row in db.desk_sessions.aggregate(session_pipeline)
    }

    occupied_ids = {
        s["desk_id"]
        for s in db.desk_sessions.find({"finished_at": None}, {"desk_id": 1})
    }

    err_match: dict = {"severity": "error", "context.desk_id": {"$exists": True}}
    warn_match: dict = {"severity": "warning", "context.desk_id": {"$exists": True}}
    if cutoff is not None:
        err_match["received_at"] = {"$gte": cutoff}
        warn_match["received_at"] = {"$gte": cutoff}

    errors = {
        r["_id"]: r["count"]
        for r in db.frontend_errors.aggregate(
            [
                {"$match": err_match},
                {"$group": {"_id": "$context.desk_id", "count": {"$sum": 1}}},
            ]
        )
    }

    warnings = {
        r["_id"]: r["count"]
        for r in db.frontend_errors.aggregate(
            [
                {"$match": warn_match},
                {"$group": {"_id": "$context.desk_id", "count": {"$sum": 1}}},
            ]
        )
    }

    out: list[DeskResponse] = []
    for desk in db.desks.find():
        desk_id = str(desk["_id"])
        sess = sessions_agg.get(desk_id, {})
        data = list(db.env_data.find({"desk_id":desk_id}))
        if data is None:
            data = []

        env_data = {}
        if len(data) > 0:
            env_data = data[len(data) - 1]

        out.append(
            DeskResponse(
                _id=desk_id,
                name=desk.get("name", desk_id),
                occupied=desk_id in occupied_ids,
                time_used_min=round(sess.get("time_used_min") or 0.0, 1),
                unique_users=int(sess.get("unique_users") or 0),
                temperature=int(env_data.get("temperature") or 0),
                humidity=round(env_data.get("humidity") or 0.0,1),
                light=round(env_data.get("light") or 0.0,2),
                errors=errors.get(desk_id, 0),
                warnings=warnings.get(desk_id, 0),
            )
        )
    return out
