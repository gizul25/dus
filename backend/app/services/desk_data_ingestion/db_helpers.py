from pymongo.database import Database


def db_get_last_desk_api_objects(db: Database) -> list[dict]:
    return list(db.last_desk_api_fetch.find({}))


def db_get_all_realtime_objects(db: Database, desk_id: str) -> list[dict]:
    cursor = db.realtime_desk_api_data.find({"desk_id": desk_id}).sort("timestamp", -1)
    return list(cursor)
