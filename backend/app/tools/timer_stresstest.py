import os
from datetime import datetime, timezone, timedelta

from pymongo import MongoClient
import httpx

BACKEND_HOSTNAME = "http://nginx:8080/api"

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db_name = os.environ["DBNAME"]
db = mongo_client[db_name]

NUM_TIMESTAMPS = 100

assert db.timers.count_documents({}) == 0

ids = []
for i in range(NUM_TIMESTAMPS):
    timestamp = datetime.now(timezone.utc) + timedelta(seconds=60)
    print('timestamp', str(timestamp))
    res = httpx.post(f'{BACKEND_HOSTNAME}/timer/', json={
        'trigger_timestamp': str(timestamp)
    })
    assert res.status_code == 201
    id = res.json()
    ids.append(id)

print(ids)

# Check DB that all timers are used up, and check logs that timer IDs were processed correctly (non-overlapping between instances)