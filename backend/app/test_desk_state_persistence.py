from datetime import datetime, timedelta, timezone

import pytest

import app.desk_reminder as desk_reminder
import app.routers.desk as desk_router
from app.desk_tracking import DeskPosition, DeskTracker, HeightReading, TimerProfile


def test_tracker_snapshot_restores_active_timer_and_reminder_state():
    tracker = DeskTracker(TimerProfile(sitting_target_minutes=1))
    start = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)

    tracker.record(HeightReading(height_cm=65, recorded_at=start))
    status = tracker.record(
        HeightReading(height_cm=65, recorded_at=start + timedelta(minutes=1))
    )
    tracker.reminder_triggered = True

    restored = DeskTracker()
    restored.restore_snapshot(tracker.snapshot())

    assert status.reminder_due is True
    assert restored.position == DeskPosition.SITTING
    assert restored.position_seconds == 60
    assert restored.last_reading_at == start + timedelta(minutes=1)
    assert restored.current_period is not None
    assert restored.status().reminder_due is False


@pytest.mark.anyio
async def test_tracker_and_reminder_state_survive_database_reload(app, client):
    profile = TimerProfile(sitting_target_minutes=1)
    await client.post("/pref/", json={"led_switch": True})
    await client.put("/desk/profile", json=profile.model_dump())
    start = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)

    first = await client.post(
        "/desk/readings",
        json=HeightReading(height_cm=65, recorded_at=start).model_dump(mode="json"),
    )
    due = await client.post(
        "/desk/readings",
        json=HeightReading(
            height_cm=65,
            recorded_at=start + timedelta(minutes=1),
        ).model_dump(mode="json"),
    )

    assert first.status_code == 200
    assert due.status_code == 200
    assert due.json()["reminder_due"] is True
    assert desk_reminder.ordinary_reminder_active is True

    desk_router.restore_desk_state(app.db)

    assert desk_router.tracker.position == DeskPosition.SITTING
    assert desk_router.tracker.position_seconds == 60
    assert desk_router.tracker.status().reminder_due is False
    assert len(desk_router.tracker.measurements.list()) == 2
    assert desk_reminder.ordinary_reminder_active is True
