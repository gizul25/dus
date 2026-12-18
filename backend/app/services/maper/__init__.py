"""Map router — layout read/write + full map fetch with live data."""
import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from pydantic import BaseModel

from ...dependencies import get_current_admin, get_current_user
from .map_data import (
    FloorWrite,
    LayoutResponse,
    MapResponse,
    Timeframe,
)
from .map_service import MapService

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/map",
    tags=["map"],
    responses={404: {"description": "Not found"}},
)


class SaveLayoutInput(BaseModel):
    floors: list[FloorWrite]


def get_map_service(request: Request) -> MapService:
    service = getattr(request.app, "map_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Map service is not initialized",
        )
    return service


@router.get("/", response_model=MapResponse)
def get_map(
    request: Request,
    timeframe: Timeframe = "week",
    current_user: dict = Depends(get_current_user),
    service: MapService = Depends(get_map_service),
) -> MapResponse:
    return service.get_map(timeframe=timeframe)


@router.get(
    "/layout",
    response_model=LayoutResponse,
    dependencies=[Depends(get_current_admin)],
)
def get_layout(service: MapService = Depends(get_map_service)) -> LayoutResponse:
    return LayoutResponse(floors=service.get_layout())


@router.put(
    "/layout",
    response_model=LayoutResponse,
    dependencies=[Depends(get_current_admin)],
)
def save_layout(
    payload: Annotated[SaveLayoutInput, Body(...)],
    service: MapService = Depends(get_map_service),
) -> LayoutResponse:
    floors: list[dict] = []
    for f in payload.floors:
        floor_id = f.id or f"floor-{uuid.uuid4().hex[:8]}"
        floors.append({
            "_id": floor_id,
            "name": f.name,
            "order": f.order,
            "rooms": [r.model_dump() for r in f.rooms],
            "desks": [d.model_dump() for d in f.desks],
        })
    saved = service.save_layout(floors)
    return LayoutResponse(floors=saved)


async def lifespan_start(app) -> None:
    app.db.map_floors.create_index("order")
    app.map_service = MapService(app.db)
    logger.info("Map service initialized")


async def lifespan_stop(app) -> None:
    app.map_service = None