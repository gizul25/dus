from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from ..dependencies import get_current_user
from ..desk_reminder import (
    check_height,
    enable_reminder,
    get_saved_preferences,
    is_forced_standup_reminder,
    reminder_functionality,
)
from ..desk_state import (
    initialize_desk_state,
    locked_desk_state,
    read_desk_state,
)
from ..desk_tracking import (
    DeskPosition,
    DeskStatus,
    HeightReading,
    NamedTimerProfile,
    SittingPeriod,
    TimerProfile,
    TimerProfileInput,
)

from ..check_in_out import CheckInOutSystem

router = APIRouter(prefix="/desk", tags=["desk"])


def restore_desk_state(db: Any) -> None:
    initialize_desk_state(db)


@router.get("/profile", response_model=TimerProfile)
async def read_profile(request: Request) -> TimerProfile:
    return read_desk_state(request.app.db).tracker.profile


@router.put("/profile", response_model=TimerProfile)
async def update_profile(profile: TimerProfile, request: Request) -> TimerProfile:
    with locked_desk_state(request.app.db) as state:
        state.tracker.update_profile(profile)
        active = state.profiles.get_profile(state.profiles.active_profile_id)
        if active is not None:
            state.profiles.update_profile(
                active.profile_id,
                TimerProfileInput(name=active.name, settings=profile),
            )
        return state.tracker.profile


@router.get("/profiles", response_model=list[NamedTimerProfile])
async def list_profiles(request: Request) -> list[NamedTimerProfile]:
    return read_desk_state(request.app.db).profiles.list_profiles()


@router.post(
    "/profiles",
    response_model=NamedTimerProfile,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(
    profile: TimerProfileInput,
    request: Request,
) -> NamedTimerProfile:
    with locked_desk_state(request.app.db) as state:
        return state.profiles.create_profile(profile)


@router.put("/profiles/{profile_id}", response_model=NamedTimerProfile)
async def update_named_profile(
    profile_id: str,
    profile: TimerProfileInput,
    request: Request,
) -> NamedTimerProfile:
    with locked_desk_state(request.app.db) as state:
        saved = state.profiles.update_profile(profile_id, profile)
        if saved is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        if profile_id == state.profiles.active_profile_id:
            state.tracker.update_profile(saved.settings)
        return saved


@router.delete("/profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(profile_id: str, request: Request) -> Response:
    with locked_desk_state(request.app.db) as state:
        if state.profiles.get_profile(profile_id) is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        if not state.profiles.delete_profile(profile_id):
            raise HTTPException(
                status_code=409,
                detail="Cannot delete the default or active profile",
            )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/profiles/{profile_id}/activate", response_model=NamedTimerProfile)
async def activate_profile(profile_id: str, request: Request) -> NamedTimerProfile:
    with locked_desk_state(request.app.db) as state:
        profile = state.profiles.activate_profile(profile_id)
        if profile is None:
            raise HTTPException(status_code=404, detail="Profile not found")
        state.tracker.update_profile(profile.settings)
        return profile


@router.post("/readings", response_model=DeskStatus)
def record_reading(reading: HeightReading, request: Request) -> DeskStatus:
    db = request.app.db
    with locked_desk_state(db) as state:
        tracker = state.tracker
        if tracker.last_reading_at is not None and reading.recorded_at < tracker.last_reading_at:
            raise HTTPException(
                status_code=422,
                detail="recorded_at cannot precede the previous reading",
            )

        sequence = state.last_sequence + 1
        db["desk_measurements"].insert_one(
            {"sequence": sequence, **reading.model_dump()}
        )
        previous_period_count = len(tracker.sitting_periods.list())
        try:
            desk_status = tracker.record(reading)
        except ValueError:
            db["desk_measurements"].delete_one({"sequence": sequence})
            raise

        state.last_sequence = sequence
        if desk_status.reminder_due:
            preferences = get_saved_preferences(request)
            enable_reminder(reminder_functionality(preferences), state.reminders)
            is_forced_standup_reminder(preferences, state.reminders)
            tracker.reminder_triggered = True
        if desk_status.position == DeskPosition.STANDING:
            check_height(
                desk_status.height_cm,
                tracker.profile.standing_min_height_cm,
                state.reminders,
            )

        new_periods = tracker.sitting_periods.list()[previous_period_count:]
        for period in new_periods:
            db["desk_sitting_periods"].replace_one(
                {"_id": sequence},
                {"_id": sequence, "sequence": sequence, **period.model_dump()},
                upsert=True,
            )
        return desk_status


@router.get("/measurements", response_model=list[HeightReading])
async def read_measurements(
    request: Request,
    limit: int | None = None,
) -> list[HeightReading]:
    db = request.app.db
    state = read_desk_state(db)
    cursor = db["desk_measurements"].find(
        {"sequence": {"$lte": state.last_sequence}}
    ).sort("sequence", -1)
    if limit is not None and limit > 0:
        cursor = cursor.limit(limit)
    items = [
        HeightReading.model_validate(
            {
                "height_cm": item["height_cm"],
                "recorded_at": item["recorded_at"],
            }
        )
        for item in cursor
    ]
    return list(reversed(items))


@router.get("/sitting-periods", response_model=list[SittingPeriod])
async def read_sitting_periods(
    request: Request,
    limit: int | None = None,
) -> list[SittingPeriod]:
    db = request.app.db
    state = read_desk_state(db)
    cursor = db["desk_sitting_periods"].find(
        {"sequence": {"$lte": state.last_sequence}}
    ).sort("sequence", -1)
    if limit is not None and limit > 0:
        cursor = cursor.limit(limit)
    periods = [SittingPeriod.model_validate(item) for item in cursor]
    return list(reversed(periods))


@router.get("/status", response_model=DeskStatus)
async def read_status(request: Request) -> DeskStatus:
    return read_desk_state(request.app.db).tracker.status()


@router.post("/{desk_id}/checkin", response_model=bool)
async def checkin(
    desk_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> bool:
    db = request.app.db
    if db["desks"].find_one({"_id": desk_id}) is None:
        return False

    user_id = str(current_user["_id"])
    assignments = db["desk_assignments"]
    current = assignments.find_one({"_id": user_id})
    if current is not None and current.get("current_desk_id") == desk_id:
        return False

    try:
        result = assignments.update_one(
            {"_id": user_id},
            {"$set": {"current_desk_id": desk_id}},
            upsert=True,
        )
    except DuplicateKeyError:
        other_user = assignments.find_one(
            {"current_desk_id": desk_id, "_id": {"$ne": user_id}}
        )
        if other_user is not None:
            return False
        try:
            result = assignments.update_one(
                {"_id": user_id},
                {"$set": {"current_desk_id": desk_id}},
                upsert=True,
            )
        except DuplicateKeyError:
            return False
    return result.modified_count == 1 or result.upserted_id is not None


@router.post("/{desk_id}/checkout", response_model=bool)
async def checkout(
    desk_id: str,
    request: Request,
    current_user: dict = Depends(get_current_user),
) -> bool:
    result = request.app.db["desk_assignments"].update_one(
        {
            "_id": str(current_user["_id"]),
            "current_desk_id": desk_id,
        },
        {"$set": {"current_desk_id": None}},
    )
    return result.modified_count == 1
