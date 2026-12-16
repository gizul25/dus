from datetime import datetime, timedelta, timezone
import os
import random
from pymongo import MongoClient

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db_name = os.environ["DBNAME"]
db = mongo_client[db_name]

now = datetime.now(timezone.utc)
today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

desks = list(db["desks"].find())

# Desk in desks
# - _id
# - name

# Env_data in env_data
# - _id
# - timestamp
# - light
# - humidity
# - temperature

def _clamp_to_today(target: datetime) -> datetime:
    if target < today_start:
        return today_start + (now - today_start) / 2
    return target


def today_seconds_ago(seconds: float) -> datetime:
    return _clamp_to_today(now - timedelta(seconds=seconds))


def seed() -> None:
    env_list: list[dict] = []
    for desk in desks:
        print(desk["_id"])
        for i in range(100, 1, -1):
            data: dict = {
                "desk_id": desk["_id"],
                "timestamp": today_seconds_ago(i * 5),
                "light": 0.50 + random.random() * 0.5,
                "humidity": 75 + round(random.random() * 25),
                "temperature": 16 + round(random.random() * 8),
            }
            env_list.append(data)
    print(env_list)
    db["env_data"].insert_many(env_list)

seed()