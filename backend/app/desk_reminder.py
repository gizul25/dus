from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel

from .state_lock import shared_state_lock


class ReminderPreferences(BaseModel):
    led_switch: bool = False
    notification_switch: bool = False
    buzzer_switch: bool = False
    forced_standup_switch: bool = False


@dataclass
class ReminderState:
    ordinary_reminder_active: bool = False
    forced_standup_active: bool = False


reminder = APIRouter()


@reminder.post("/pref/")
def pref(preferences: ReminderPreferences, request: Request) -> ReminderPreferences:
    request.app.db["reminder_preferences"].update_one(
        {"_id": "default"},
        {"$set": preferences.model_dump()},
        upsert=True,
    )
    return preferences


@reminder.get("/pref/")
def _pref(request: Request) -> ReminderPreferences:
    return get_saved_preferences(request)


def reminder_functionality(preferences: ReminderPreferences) -> list[str]:
    reminder_options = {
        "led_switch": preferences.led_switch,
        "notification_switch": preferences.notification_switch,
        "buzzer_switch": preferences.buzzer_switch,
    }
    return [name for name, enabled in reminder_options.items() if enabled]


def is_forced_standup_reminder(
    preferences: ReminderPreferences,
    state: ReminderState,
) -> bool:
    if preferences.forced_standup_switch:
        state.forced_standup_active = True
    return state.forced_standup_active


def check_height(height: float, min_height: float, state: ReminderState) -> bool:
    if state.forced_standup_active and height >= min_height:
        state.forced_standup_active = False
    if state.ordinary_reminder_active and height >= min_height:
        state.ordinary_reminder_active = False
    return state.forced_standup_active


def dismiss_reminder(state: ReminderState) -> bool:
    if not state.forced_standup_active:
        state.ordinary_reminder_active = False
    return state.ordinary_reminder_active


def get_saved_preferences(request: Request) -> ReminderPreferences:
    saved = request.app.db["reminder_preferences"].find_one({"_id": "default"})
    if saved is None:
        return ReminderPreferences()
    return ReminderPreferences.model_validate(saved)


def load_reminder_state(db: Any) -> ReminderState:
    saved = db["desk_state"].find_one({"_id": "active"}) or {}
    return ReminderState(
        ordinary_reminder_active=bool(saved.get("ordinary_reminder_active", False)),
        forced_standup_active=bool(saved.get("forced_standup_active", False)),
    )


def persist_reminder_state(db: Any, state: ReminderState) -> None:
    db["desk_state"].update_one(
        {"_id": "active"},
        {
            "$set": {
                "ordinary_reminder_active": state.ordinary_reminder_active,
                "forced_standup_active": state.forced_standup_active,
            }
        },
        upsert=True,
    )


def enable_reminder(enable: list[str], state: ReminderState) -> bool:
    if enable:
        state.ordinary_reminder_active = True
    return state.ordinary_reminder_active


@reminder.post("/mock_timer_timeout/")
def mock_timer(request: Request) -> list[str]:
    db = request.app.db
    with shared_state_lock(db):
        state = load_reminder_state(db)
        enabled_reminders = reminder_functionality(get_saved_preferences(request))
        enable_reminder(enabled_reminders, state)
        persist_reminder_state(db, state)
    return enabled_reminders


@reminder.post("/mock_timer_timeout_optional_standup/")
def mock_timer_optional_standup(request: Request) -> bool:
    db = request.app.db
    with shared_state_lock(db):
        state = load_reminder_state(db)
        result = is_forced_standup_reminder(get_saved_preferences(request), state)
        persist_reminder_state(db, state)
    return result


@reminder.post("/mock_height/")
async def mock_height(height: int, request: Request) -> bool:
    db = request.app.db
    with shared_state_lock(db):
        state = load_reminder_state(db)
        result = check_height(height, 95, state)
        persist_reminder_state(db, state)
    return result


@reminder.post("/dismissed_reminder/")
async def dismissed_reminder(request: Request) -> bool:
    db = request.app.db
    with shared_state_lock(db):
        state = load_reminder_state(db)
        result = dismiss_reminder(state)
        persist_reminder_state(db, state)
    return result
