"""Pydantic models for the map service."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Timeframe = Literal["today", "week", "month", "all"]


class Chairs(BaseModel):
    n: int = 0
    e: int = 0
    s: int = 0
    w: int = 0


class Room(BaseModel):
    id: str
    name: str
    cells: list[str]
    color: str | None = None


class DeskLayout(BaseModel):
    id: str
    name: str
    px: int
    py: int
    pw: int
    ph: int
    rotation: float = 0
    chairs: Chairs = Chairs()


class Floor(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    name: str
    order: int
    rooms: list[Room] = []
    desks: list[DeskLayout] = []


class FloorWrite(BaseModel):
    id: str | None = None
    name: str
    order: int
    rooms: list[Room] = []
    desks: list[DeskLayout] = []


class DeskRead(BaseModel):
    id: str
    name: str
    px: int
    py: int
    pw: int
    ph: int
    rotation: float
    chairs: Chairs
    online: bool
    occupied: bool
    occupied_by_user_id: str | None = None
    occupied_by_user_name: str | None = None
    occupied_since: datetime | None = None
    temperature: float
    humidity: float
    light: float
    errors: int
    warnings: int
    usage_min: float


class FloorRead(BaseModel):
    id: str
    name: str
    order: int
    rooms: list[Room]
    desks: list[DeskRead]


class MapResponse(BaseModel):
    floors: list[FloorRead]


class LayoutResponse(BaseModel):
    floors: list[Floor]