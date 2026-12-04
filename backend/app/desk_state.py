from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Generator

from .desk_reminder import ReminderState
from .desk_tracking import (
    DeskTracker,
    HeightReading,
    SittingPeriod,
    TimerProfileRegistry,
)
from .state_lock import shared_state_lock


@dataclass
class DeskRuntimeState:
    tracker: DeskTracker
    profiles: TimerProfileRegistry
    last_sequence: int
    reminders: ReminderState


def _state_from_saved(saved: dict[str, Any]) -> DeskRuntimeState:
    tracker = DeskTracker()
    if "tracker" in saved:
        tracker.restore_snapshot(saved["tracker"])

    profiles = TimerProfileRegistry(tracker.profile)
    if "profiles" in saved:
        profiles.restore_snapshot(saved["profiles"])

    return DeskRuntimeState(
        tracker=tracker,
        profiles=profiles,
        last_sequence=int(saved.get("last_sequence", 0)),
        reminders=ReminderState(
            ordinary_reminder_active=bool(
                saved.get("ordinary_reminder_active", False)
            ),
            forced_standup_active=bool(
                saved.get("forced_standup_active", False)
            ),
        ),
    )


def read_desk_state(db: Any) -> DeskRuntimeState:
    saved = db["desk_state"].find_one({"_id": "active"}) or {}
    return _state_from_saved(saved)


def _persist_closed_periods(db: Any, sequence: int, periods: list[SittingPeriod]) -> None:
    for period in periods:
        db["desk_sitting_periods"].replace_one(
            {"_id": sequence},
            {"_id": sequence, "sequence": sequence, **period.model_dump()},
            upsert=True,
        )


def load_desk_state(db: Any) -> DeskRuntimeState:
    saved = db["desk_state"].find_one({"_id": "active"}) or {}
    state = _state_from_saved(saved)
    sequence = state.last_sequence
    tracker = state.tracker
    for measurement in db["desk_measurements"].find(
        {"sequence": {"$gt": sequence}}
    ).sort("sequence", 1):
        measurement_sequence = int(measurement["sequence"])
        reading = HeightReading.model_validate(
            {
                "height_cm": measurement["height_cm"],
                "recorded_at": measurement["recorded_at"],
            }
        )
        previous_period_count = len(tracker.sitting_periods.list())
        tracker.record(reading)
        sequence = measurement_sequence
        new_periods = tracker.sitting_periods.list()[previous_period_count:]
        _persist_closed_periods(db, sequence, new_periods)

    state.last_sequence = sequence
    return state


def save_desk_state(db: Any, state: DeskRuntimeState) -> None:
    db["desk_state"].replace_one(
        {"_id": "active"},
        {
            "_id": "active",
            "tracker": state.tracker.snapshot(),
            "profiles": state.profiles.snapshot(),
            "last_sequence": state.last_sequence,
            "ordinary_reminder_active": state.reminders.ordinary_reminder_active,
            "forced_standup_active": state.reminders.forced_standup_active,
        },
        upsert=True,
    )


@contextmanager
def locked_desk_state(db: Any) -> Generator[DeskRuntimeState, None, None]:
    with shared_state_lock(db):
        state = load_desk_state(db)
        yield state
        save_desk_state(db, state)


def initialize_desk_state(db: Any) -> None:
    db["desk_measurements"].create_index("sequence", unique=True)
    db["desk_sitting_periods"].create_index("sequence", unique=True)
    db["desk_assignments"].create_index(
        "current_desk_id",
        unique=True,
        partialFilterExpression={"current_desk_id": {"$type": "string"}},
    )
    with locked_desk_state(db):
        pass
