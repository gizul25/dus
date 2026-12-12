import sys

sys.path.append("/app/backend")

import asyncio
import os
from pprint import pprint

from pymongo import MongoClient

from app.services.desk_data_ingestion.db_helpers import (
    db_get_all_realtime_objects,
    db_get_last_desk_api_objects,
)
from app.services.desk_data_ingestion.desk_data_ingestion import (
    db_get_latest_realtime_desk_data,
    db_get_timer,
)


async def run():
    mongo_client = MongoClient(os.environ["MONGODB_URL"])
    db_name = os.environ["DBNAME"]
    db = mongo_client[db_name]

    api_objects = db_get_last_desk_api_objects(db)
    pprint(api_objects)

    res = db_get_timer(db, "4b86abab-56e3-4761-9ac3-6983240538c8")
    print("res", res)

    realtime_objects = db_get_all_realtime_objects(
        db, "3f457c7f-5d52-4767-89a9-459ed8a8ef5f"
    )
    pprint(realtime_objects)

    most_recent = db_get_latest_realtime_desk_data(
        db, "3f457c7f-5d52-4767-89a9-459ed8a8ef5f"
    )
    print('most_recent', most_recent)
    
    most_recent = db_get_latest_realtime_desk_data(
        db, "abcdef"
    )
    print('most_recent', most_recent)

asyncio.run(run())
