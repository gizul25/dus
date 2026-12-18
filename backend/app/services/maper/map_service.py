from datetime import datetime, timedelta, timezone

from pymongo.database import Database

from .map_data import (
    DeskRead,
    Floor,
    FloorRead,
    MapResponse,
    Timeframe,
)


def _timeframe_cutoff(timeframe: Timeframe) -> datetime | None:
    now = datetime.now(timezone.utc)
    if timeframe == "today":
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if timeframe == "week":
        return now - timedelta(days=7)
    if timeframe == "month":
        return now - timedelta(days=30)
    return None


class MapService:
    def __init__(self, db: Database):
        self.db = db

    def get_layout(self) -> list[Floor]:
        docs = list(self.db.map_floors.find().sort("order", 1))
        return [Floor(**doc) for doc in docs]

    def save_layout(self, floors: list[dict]) -> list[Floor]:
        new_ids = {f["_id"] for f in floors}
        self.db.map_floors.delete_many({"_id": {"$nin": list(new_ids)}})
        for f in floors:
            self.db.map_floors.replace_one({"_id": f["_id"]}, f, upsert=True)
        return self.get_layout()

    def get_map(self, timeframe: Timeframe = "week") -> MapResponse:
        layout_floors = self.get_layout()
        all_desk_ids = [d.id for floor in layout_floors for d in floor.desks]

        live = self._desk_live_data(all_desk_ids, timeframe)
        existing = {
            str(d["_id"])
            for d in self.db.desks.find(
                {"_id": {"$in": all_desk_ids}}, {"_id": 1}
            )
        }

        out_floors: list[FloorRead] = []
        for floor in layout_floors:
            desk_reads: list[DeskRead] = []
            for desk in floor.desks:
                data = live.get(desk.id, {})
                desk_reads.append(DeskRead(
                    id=desk.id,
                    name=desk.name,
                    px=desk.px,
                    py=desk.py,
                    pw=desk.pw,
                    ph=desk.ph,
                    rotation=desk.rotation,
                    chairs=desk.chairs,
                    online=desk.id in existing,
                    occupied=data.get("occupied", False),
                    occupied_by_user_id=data.get("occupied_by_user_id"),
                    occupied_by_user_name=data.get("occupied_by_user_name"),
                    occupied_since=data.get("occupied_since"),
                    temperature=data.get("temperature", 0.0),
                    humidity=data.get("humidity", 0.0),
                    light=data.get("light", 0.0),
                    errors=data.get("errors", 0),
                    warnings=data.get("warnings", 0),
                    usage_min=data.get("usage_min", 0.0),
                ))
            out_floors.append(FloorRead(
                id=floor.id,
                name=floor.name,
                order=floor.order,
                rooms=floor.rooms,
                desks=desk_reads,
            ))

        return MapResponse(floors=out_floors)

    def _desk_live_data(
        self, desk_ids: list[str], timeframe: Timeframe
    ) -> dict[str, dict]:
        if not desk_ids:
            return {}

        now = datetime.now(timezone.utc)
        cutoff = _timeframe_cutoff(timeframe)

        open_sessions = list(self.db.desk_sessions.find(
            {"desk_id": {"$in": desk_ids}, "finished_at": None},
            {"desk_id": 1, "user_id": 1, "started_at": 1},
        ))
        occupied_ids = {s["desk_id"] for s in open_sessions}

        occupied_by: dict[str, dict] = {}
        if open_sessions:
            user_ids = list({s["user_id"] for s in open_sessions if s.get("user_id")})
            users = {
                str(u["_id"]): (
                    f"{u.get('first_name', '')} {u.get('last_name', '')}".strip()
                    or str(u["_id"])
                )
                for u in self.db.users.find(
                    {"_id": {"$in": user_ids}},
                    {"first_name": 1, "last_name": 1},
                )
            }
            for s in open_sessions:
                if s["desk_id"] not in occupied_by:
                    occupied_by[s["desk_id"]] = {
                        "user_id": s["user_id"],
                        "user_name": users.get(s["user_id"], s["user_id"]),
                        "started_at": s["started_at"],
                    }

        session_match: dict = {"desk_id": {"$in": desk_ids}}
        if cutoff is not None:
            session_match["started_at"] = {"$gte": cutoff}
        usage_pipeline = [
            {"$match": session_match},
            {"$addFields": {"duration_min": {"$divide": [
                {"$subtract": [{"$ifNull": ["$finished_at", now]}, "$started_at"]},
                60000,
            ]}}},
            {"$group": {"_id": "$desk_id", "time_used_min": {"$sum": "$duration_min"}}},
        ]
        usage = {
            row["_id"]: round(row["time_used_min"] or 0.0, 1)
            for row in self.db.desk_sessions.aggregate(usage_pipeline)
        }

        err_match: dict = {"severity": "error", "context.desk_id": {"$in": desk_ids}}
        warn_match: dict = {"severity": "warning", "context.desk_id": {"$in": desk_ids}}
        if cutoff is not None:
            err_match["received_at"] = {"$gte": cutoff}
            warn_match["received_at"] = {"$gte": cutoff}
        errors = {
            r["_id"]: r["count"]
            for r in self.db.frontend_errors.aggregate([
                {"$match": err_match},
                {"$group": {"_id": "$context.desk_id", "count": {"$sum": 1}}},
            ])
        }
        warnings = {
            r["_id"]: r["count"]
            for r in self.db.frontend_errors.aggregate([
                {"$match": warn_match},
                {"$group": {"_id": "$context.desk_id", "count": {"$sum": 1}}},
            ])
        }

        env = {
            row["_id"]: {
                "temperature": float(row.get("temperature") or 0),
                "humidity": float(row.get("humidity") or 0),
                "light": float(row.get("light") or 0),
            }
            for row in self.db.env_data.aggregate([
                {"$match": {"desk_id": {"$in": desk_ids}}},
                {"$sort": {"received_at": -1}},
                {"$group": {
                    "_id": "$desk_id",
                    "temperature": {"$first": "$temperature"},
                    "humidity": {"$first": "$humidity"},
                    "light": {"$first": "$light"},
                }},
            ])
        }

        out: dict[str, dict] = {}
        for desk_id in desk_ids:
            e = env.get(desk_id, {})
            ob = occupied_by.get(desk_id, {})
            out[desk_id] = {
                "occupied": desk_id in occupied_ids,
                "occupied_by_user_id": ob.get("user_id"),
                "occupied_by_user_name": ob.get("user_name"),
                "occupied_since": ob.get("started_at"),
                "usage_min": usage.get(desk_id, 0.0),
                "errors": errors.get(desk_id, 0),
                "warnings": warnings.get(desk_id, 0),
                "temperature": e.get("temperature", 0.0),
                "humidity": e.get("humidity", 0.0),
                "light": e.get("light", 0.0),
            }
        return out