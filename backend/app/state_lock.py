from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from time import monotonic, sleep
from typing import Any, Generator
from uuid import uuid4

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError


@contextmanager
def shared_state_lock(db: Any) -> Generator[None, None, None]:
    locks = db["application_locks"]
    try:
        locks.update_one(
            {"_id": "desk-state"},
            {
                "$setOnInsert": {
                    "owner": None,
                    "lease_expires_at": datetime(1970, 1, 1, tzinfo=timezone.utc),
                }
            },
            upsert=True,
        )
    except DuplicateKeyError:
        pass

    owner = uuid4().hex
    deadline = monotonic() + 35
    while True:
        now = datetime.now(timezone.utc)
        lock = locks.find_one_and_update(
            {"_id": "desk-state", "lease_expires_at": {"$lte": now}},
            {
                "$set": {
                    "owner": owner,
                    "lease_expires_at": now + timedelta(seconds=30),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        if lock is not None:
            break
        if monotonic() >= deadline:
            raise HTTPException(status_code=503, detail="Desk state is busy")
        sleep(0.05)

    try:
        yield
    finally:
        locks.update_one(
            {"_id": "desk-state", "owner": owner},
            {
                "$set": {
                    "owner": None,
                    "lease_expires_at": datetime(1970, 1, 1, tzinfo=timezone.utc),
                }
            },
        )
