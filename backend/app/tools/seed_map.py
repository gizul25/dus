import os
from pymongo import MongoClient

mongo_client = MongoClient(os.environ["MONGODB_URL"])
db_name = os.environ["DBNAME"]
db = mongo_client[db_name]

CELL_SIZE = 25


def _rect(gx: int, gy: int, gw: int, gh: int) -> list[str]:
    out: list[str] = []
    for x in range(gx, gx + gw):
        for y in range(gy, gy + gh):
            out.append(f"{x},{y}")
    return out


def _desk(
    id_: str,
    gx: int,
    gy: int,
    sx: int,
    sy: int,
    rot: float,
    chairs: dict = {"n": 0, "e": 0, "s": 0, "w": 0},
) -> dict:
    data = db.desks.find_one({"_id":id_})
    name = id_
    if data != None:
        name = data["name"]
    return {
        "id": id_,
        "name": name,
        "px": gx * CELL_SIZE,
        "py": gy * CELL_SIZE,
        "pw": sx * CELL_SIZE,
        "ph": sy * CELL_SIZE,
        "rotation": float(rot),
        "chairs": chairs,
    }


def seed_default_layout() -> None:
    db["map_floors"].delete_many({"_id": {"$in": [f"floor-{i}" for i in range(1, 10)]}})
    floors = [
        {
            "_id": "floor-1",
            "name": "Ground floor",
            "order": 0,
            "rooms": [
                {"id": "r1", "name": "Open Space",   "cells": _rect(2, 2, 23, 27), "color": None},
                {"id": "r2", "name": "Meeting Room", "cells": _rect(30, 2, 16, 14), "color": None},
                {"id": "r3", "name": "Focus Room",   "cells": _rect(30, 16, 16, 13), "color": None},
                {"id": "r4", "name": "Corridor",     "cells": _rect(25, 2, 5, 27), "color": None},
            ],
            "desks": [
                _desk("2a9ce7af-de21-4248-b31c-276d24fa02bd", 3, 4, 4, 2, 0, {"n": 1}),
                _desk("D-02", 3, 7, 4, 2, 0, {"s": 1}),
                _desk("D-03", 12, 4, 4, 2, 0, {"n": 1}),
                _desk("D-04", 12, 7, 4, 2, 0, {"s": 1}),
                _desk("D-05", 20, 4, 4, 2, 0, {"n": 1}),
                _desk("D-06", 20, 7, 4, 2, 0, {"s": 1}),
                _desk("D-07", 3, 13, 4, 2, 0, {"n": 1}),
                _desk("D-08", 3, 16, 4, 2, 0, {"s": 1}),
                _desk("D-09", 12, 13, 4, 2, 0, {"n": 1}),
                _desk("D-10", 12, 16, 4, 2, 0, {"s": 1}),
                _desk("D-11", 20, 13, 4, 2, 0, {"n": 1}),
                _desk("D-12", 20, 16, 4, 2, 0, {"s": 1}),
                _desk("D-13", 3, 22, 4, 2, 0, {"n": 1}),
                _desk("D-14", 3, 25, 4, 2, 0, {"s": 1}),
                _desk("D-15", 12, 22, 4, 2, 0, {"n": 1}),
                _desk("D-16", 12, 25, 4, 2, 0, {"s": 1}),
                _desk("D-17", 20, 22, 4, 2, 0, {"n": 1}),
                _desk("D-18", 20, 25, 4, 2, 0, {"s": 1}),
                _desk("D-19", 33, 5, 10, 3, 0, {"n": 5, "e": 1, "s": 5, "w": 1}),
                _desk("6768869b-c67a-4a18-b845-e974a4e6542a", 33, 10, 10, 3, 0, {"n": 5, "e": 1, "s": 5, "w": 1}),
                _desk("D-21", 31, 18, 4, 2, -22.5, {"s": 1}),
                _desk("D-22", 36, 18, 4, 2, -22.5, {"s": 1}),
                _desk("D-23", 41, 18, 4, 2, -22.5, {"s": 1}),
                _desk("D-24", 31, 25, 4, 2, 22.5, {"n": 1}),
                _desk("D-25", 36, 25, 4, 2, 22.5, {"n": 1}),
                _desk("D-26", 41, 25, 4, 2, 22.5, {"n": 1}),
            ],
        },
        {
            "_id": "floor-2",
            "name": "First floor",
            "order": 1,
            "rooms": [
                {"id": "r4", "name": "Engineering", "cells": _rect(2, 2, 44, 14), "color": None},
                {"id": "r5", "name": "Meeting A",   "cells": _rect(2, 18, 20, 10), "color": None},
                {"id": "r6", "name": "Meeting B",   "cells": _rect(24, 18, 22, 10), "color": None},
            ],
            "desks": [
                _desk("D-13", 4, 6, 4, 2, 0),
                _desk("D-14", 9, 6, 4, 2, 0),
                _desk("D-15", 14, 6, 4, 2, 0),
                _desk("D-16", 19, 6, 4, 2, 0),
            ],
        },
    ]
    db["map_floors"].insert_many(floors)
seed_default_layout()