# For Development.

import os
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db = mongo_client[os.environ["DBNAME"]]

now = datetime.now(timezone.utc)
time = 0

for a in list(db["desk_sessions"].find({"user_id":"admin-user"})):
    finished = a["finished_at"] 
    if finished is None:
        finished = now
    time += round((finished.replace(tzinfo=None) - a["started_at"]).total_seconds() / 60)

print(time)