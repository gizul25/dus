from fastapi import APIRouter, HTTPException, Response, status, Request, Depends

from ..desk_tracking import (
    DeskStatus,
    DeskTracker,
    HeightReading,
    NamedTimerProfile,
    SittingPeriod,
    TimerProfile,
    TimerProfileInput,
    TimerProfileRegistry,
    DeskStatusRepository,
    UserStatusRepository,
    DeskPosition,
    UserStatus
)
from ..check_in_out import CheckInOutSystem

from ..desk_reminder import (
    get_saved_preferences,
    reminder_functionality,
    is_forced_standup_reminder,
    check_height
)

from ..desk_reminder import enable_reminder

from ..dependencies import get_current_user

router = APIRouter(prefix="/desk", tags=["desk"])
tracker = DeskTracker()
profile_registry = TimerProfileRegistry(tracker.profile)

desk_statuses = DeskStatusRepository()
user_statuses = UserStatusRepository()
check_in_out_system = CheckInOutSystem(desk_statuses, user_statuses)


@router.get("/profile", response_model=TimerProfile)
async def read_profile() -> TimerProfile:
    return tracker.profile


@router.put("/profile", response_model=TimerProfile)
async def update_profile(profile: TimerProfile) -> TimerProfile:
    tracker.update_profile(profile)
    active = profile_registry.get_profile(profile_registry.active_profile_id)
    if active is not None:
        profile_registry.update_profile(
            active.profile_id,
            TimerProfileInput(name=active.name, settings=profile),
        )
    return tracker.profile


@router.get("/profiles", response_model=list[NamedTimerProfile])
async def list_profiles() -> list[NamedTimerProfile]:
    return profile_registry.list_profiles()


@router.post(
    "/profiles",
    response_model=NamedTimerProfile,
    status_code=status.HTTP_201_CREATED,
)
async def create_profile(profile: TimerProfileInput) -> NamedTimerProfile:
    return profile_registry.create_profile(profile)


@router.put("/profiles/{profile_id}", response_model=NamedTimerProfile)
async def update_named_profile(
    profile_id: str,
    profile: TimerProfileInput,
) -> NamedTimerProfile:
    saved = profile_registry.update_profile(profile_id, profile)
    if saved is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    if profile_id == profile_registry.active_profile_id:
        tracker.update_profile(saved.settings)
    return saved


@router.delete("/profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(profile_id: str) -> Response:
    if profile_registry.get_profile(profile_id) is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    if not profile_registry.delete_profile(profile_id):
        raise HTTPException(status_code=409, detail="Cannot delete the default or active profile")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/profiles/{profile_id}/activate", response_model=NamedTimerProfile)
async def activate_profile(profile_id: str) -> NamedTimerProfile:
    profile = profile_registry.activate_profile(profile_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    tracker.update_profile(profile.settings)
    return profile


@router.post("/readings", response_model=DeskStatus)
def record_reading(reading: HeightReading, request: Request) -> DeskStatus:
    if tracker.last_reading_at is not None and reading.recorded_at < tracker.last_reading_at:
        raise HTTPException(status_code=422, detail="recorded_at cannot precede the previous reading")
    desk_status = tracker.record(reading)
    if desk_status.reminder_due:
        preferences = get_saved_preferences(request)
        enabled_reminder = reminder_functionality(preferences)
        enable_reminder(enabled_reminder)
        is_forced_standup_reminder(preferences)
        tracker.reminder_triggered = True
    position = desk_status.position
    if DeskPosition.STANDING == position:
        check_height(desk_status.height_cm, tracker.profile.standing_min_height_cm)
    return desk_status


@router.get("/measurements", response_model=list[HeightReading])
async def read_measurements(limit: int | None = None) -> list[HeightReading]:
    items = tracker.measurements.list(limit)
    return items


@router.get("/sitting-periods", response_model=list[SittingPeriod])
async def read_sitting_periods(limit: int | None = None) -> list[SittingPeriod]:
    return tracker.sitting_periods.list(limit)


@router.get("/status", response_model=DeskStatus)
async def read_status() -> DeskStatus:
    return tracker.status()


@router.post("/{desk_id}/checkin", response_model=bool)
async def checkin(desk_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"]) # TODO: once, auth merges, use auth wrapper
    return check_in_out_system.checkin(desk_id, user_id)


@router.post("/{desk_id}/checkout", response_model=bool)
async def checkout(desk_id: str, current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"]) # TODO: once, auth merges, use auth wrapper
    return check_in_out_system.checkout(desk_id, user_id)

@router.get("/me")
async def get_desk(current_user: dict = Depends(get_current_user)):
    user_id = str(current_user["_id"])
    user_status = user_statuses.get(user_id)
    if user_status is None:
        user_status = UserStatus(
            id=user_id,
            current_desk_id=None
        )
        user_statuses.create(user_status)
    return {"desk_id": user_status.current_desk_id}

@router.get("/desks")
async def get_desks(request: Request, current_user: dict = Depends(get_current_user)):
    col = request.app.db.desks
    desks = list(col.find(limit=100))
    result = []
    for desk in desks:
        desk_id = str(desk["_id"])
        if desk_statuses.get(desk_id) is None:
            desk_status = DeskStatus(
                id=desk_id,
                height_cm=None,
                position=None,
                sitting_seconds=0,
                standing_seconds=0,
                position_seconds=0,
                target_seconds=None,
                timer_overdue=False,
                reminder_due=False,
                last_reading_at=None,
                current_user_id=None
            )
            desk_statuses.create(desk_status)
        desk_status = desk_statuses.get(desk_id)
        result.append({
            "id": desk_id,
            "name": desk["name"],
            "occupied": desk_status.current_user_id is not None,
            "current_user": desk_status.current_user_id == str(current_user["_id"])
        })
    return result

