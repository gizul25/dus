import os
import uuid
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db = mongo_client[os.environ["DBNAME"]]

now = datetime.now(timezone.utc)
today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)


def _clamp_to_today(target: datetime) -> datetime:
    """If `target` lands before today's UTC midnight, anchor it just after
    midnight so the "today" timeframe still shows something."""
    if target < today_start:
        return today_start + (now - today_start) / 2
    return target


def today_hours_ago(hours: float) -> datetime:
    return _clamp_to_today(now - timedelta(hours=hours))


def today_minutes_ago(minutes: float) -> datetime:
    return _clamp_to_today(now - timedelta(minutes=minutes))


def days_ago(n: float) -> datetime:
    return now - timedelta(days=n)


missing = [
    uid
    for uid in ("test-user", "admin-user")
    if db["users"].find_one({"_id": uid}) is None
]
if missing:
    raise SystemExit(f"Missing users: {missing}. Run seed_users.py first.")

db["desk_sessions"].delete_many({"user_id": {"$in": ["test-user", "admin-user"]}})
db["periods"].delete_many({"user_id": {"$in": ["test-user", "admin-user"]}})
db["frontend_errors"].delete_many({"source": "manual"})
db["desks"].delete_many({"_id": {"$in": [f"D-0{i}" for i in range(1, 6)]}})
db["desks"].insert_many([{
    "_id": f"D-0{i}", 
    "name": f"D-0{i}",
    "min_height_mm":600,
    "max_height_mm":1800,
    "desk_category_id":""
    } for i in range(1, 6)])


sessions: list[dict] = []
periods: list[dict] = []


def add_session(
    user_id: str,
    desk_id: str,
    started_at: datetime,
    *,
    duration_min: float | None,
) -> None:
    session_id = str(uuid.uuid4())

    if duration_min is None:
        finished_at = None
        status = "online"
        finished_reason = None
    else:
        finished_at = started_at + timedelta(minutes=duration_min)
        status = "offline"
        finished_reason = "checkout"

    sessions.append(
        {
            "_id": session_id,
            "user_id": user_id,
            "desk_id": desk_id,
            "status": status,
            "started_at": started_at,
            "finished_at": finished_at,
            "finished_reason": finished_reason,
            "timeout_notification_at": None,
            "timeout_action_at": None,
            "timeout_notification_timer_id": None,
            "timeout_action_timer_id": None,
            "last_activity_at": finished_at or now,
        }
    )


add_session(
    user_id="admin-user",
    desk_id="D-01",
    started_at=today_hours_ago(4),
    duration_min=None,
)

# ── Today: D-03 occupied by test-user (20m so far) ─────────────────────
add_session(
    user_id="test-user",
    desk_id="D-03",
    started_at=today_minutes_ago(20),
    duration_min=None,
)

# ── Today: D-02 two short visits by test-user ──────────────────────────
add_session(
    user_id="test-user",
    desk_id="D-02",
    started_at=today_hours_ago(3),
    duration_min=45,
)
add_session(
    user_id="test-user",
    desk_id="D-02",
    started_at=today_hours_ago(1.5),
    duration_min=30,
)

# ── Today: D-05 long session by test-user, split sit + stand ───────────
add_session(
    user_id="test-user",
    desk_id="D-05",
    started_at=today_hours_ago(5),
    duration_min=90,
)

# ── Week: D-01 extra visit by test-user (3 days ago) ───────────────────
add_session(
    user_id="test-user",
    desk_id="D-01",
    started_at=days_ago(3),
    duration_min=120,
)

# ── Week: D-04 two visits 5 days ago — two different users ─────────────
add_session(
    user_id="test-user",
    desk_id="D-04",
    started_at=days_ago(5),
    duration_min=180,
)
add_session(
    user_id="admin-user",
    desk_id="D-04",
    started_at=days_ago(5.5),
    duration_min=120,
)

# ── Month: D-03 extra visit by admin-user (20 days ago) ────────────────
add_session(
    user_id="admin-user",
    desk_id="D-03",
    started_at=days_ago(20),
    duration_min=60,
)

# ── Month: D-05 extra visit by admin-user (15 days ago) ────────────────
add_session(
    user_id="admin-user",
    desk_id="D-05",
    started_at=days_ago(15),
    duration_min=120,
)


db["desk_sessions"].insert_many(sessions)

# ── Frontend errors / warnings ─────────────────────────────────────────

seed_errors = [
    {
        "desk_id": "D-01",
        "severity": "warning",
        "message": "Null pointer in state handler",
    },
    {"desk_id": "D-02", "severity": "error", "message": "Failed to sync desk state"},
    {
        "desk_id": "D-03",
        "severity": "warning",
        "message": "Height sensor reading out of range",
    },
    {"desk_id": "D-04", "severity": "error", "message": "Connection lost — retrying"},
    {
        "desk_id": "D-04",
        "severity": "error",
        "message": "Preset profile failed to load",
    },
    {"desk_id": "D-05", "severity": "warning", "message": "Test warning"},
    {"desk_id": "D-05", "severity": "warning", "message": "Test warning"},
    {
        "desk_id": "D-05",
        "severity": "error",
        "message": "Black hole showed up and ate half of the desk",
    },
]

db["frontend_errors"].insert_many(
    [
        {
            "_id": str(uuid.uuid4()),
            "message": e["message"],
            "source": "manual",
            "severity": e["severity"],
            "context": {"desk_id": e["desk_id"]},
            "received_at": now,
        }
        for e in seed_errors
    ]
)

