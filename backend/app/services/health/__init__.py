import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ...dependencies import get_current_user


class HealthReminder(BaseModel):
    id: str = Field(alias="_id")
    desk_session_id: str
    started_at: datetime.datetimem
    time_elapsed_before_pause: float = 0
    is_paused: bool = False
    is_away_paused: bool = False
    is_user_paused: bool = False
    next_reminder_timer_id: str | None = None
    next_desk_profile_id: str | None = None
    automatic_warning_timer_id: str | None = None
    is_automatic: bool = False


class HealthReminderPreferences(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    sit_duration: int = Field(gt=0)
    stand_duration: int = Field(gt=0)
    warning_duration: int = Field(gt=0)
    main_sitting_profile_id: str | None = None
    main_standing_profile_id: str | None = None
    middle_desk_height_threshold: float | None = None
    is_automatic: bool = False


class HealthReminderPreferencesUpdate(BaseModel):
    sit_duration: int = Field(gt=0)
    stand_duration: int = Field(gt=0)
    warning_duration: int = Field(gt=0)
    main_sitting_profile_id: str | None = None
    main_standing_profile_id: str | None = None
    is_automatic: bool = False


router = APIRouter(prefix="/health-reminder", tags=["health_reminder"])


@router.get("/preferences", response_model=HealthReminderPreferences)
def get_health_reminder_preferences(
    request: Request, current_user: dict = Depends(get_current_user)
):
    # TODO: create default one if not found
    col = request.app.db.health_reminder_preferences
    preference = col.find_one({"user_id": current_user["_id"]})

    if preference is None:
        raise HTTPException(status_code=404, detail="Reminder preferences not found")
    return preference


@router.put("/preferences", response_model=HealthReminderPreferences)
def update_health_reminder_preferences(
    request: Request,
    profile: HealthReminderPreferencesUpdate,
    current_user: dict = Depends(get_current_user),
):
    col = request.app.db.health_reminder_preferences
    col_desk = request.app.db.desk_profiles

    standing_profile = None
    sitting_profile = None

    if profile.main_standing_profile_id is not None:
        standing_profile = col_desk.find_one(
            {"_id": profile.main_standing_profile_id, "user_id": current_user["_id"]}
        )

    if profile.main_sitting_profile_id is not None:
        sitting_profile = col_desk.find_one(
            {"_id": profile.main_sitting_profile_id, "user_id": current_user["_id"]}
        )

    if profile.main_standing_profile_id is not None and standing_profile is None:
        raise HTTPException(status_code=404, detail="Standing profile not found")

    if profile.main_sitting_profile_id is not None and sitting_profile is None:
        raise HTTPException(status_code=404, detail="Sitting profile not found")

    middle_height = None
    if standing_profile is not None and sitting_profile is not None:
        sit = sitting_profile["desk_height_mm"]
        stand = standing_profile["desk_height_mm"]

        if stand > sit:
            middle_height = (sit + stand) / 2
        else:
            raise HTTPException(
                status_code=422, detail="Sitting is greater than standing"
            )

    update_data = profile.model_dump()
    update_data["middle_desk_height_threshold"] = middle_height

    preference = col.update_one(
        {"user_id": current_user["_id"]},
        {"$set": update_data, "$setOnInsert": {"_id": str(uuid.uuid4())}},
        upsert=True,
    )
    find = col.find_one({"user_id": current_user["_id"]})
    return find

# desk_session_created -> create health reminder automatically