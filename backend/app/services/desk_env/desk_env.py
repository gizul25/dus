import logging 
from datetime import datetime


from fastapi import HTTPException, status
from pydantic import BaseModel, Field
from pymongo.database import Database

from ..kafka import kafka_send_event


logger = logging.getLogger(__name__)

NEXT_ENV_DATA_RECEIVE_FREQ_S = 5

class EnvironmentData(BaseModel):
    id: str = Field(alias="_id", serialization_alias="id")
    desk_id: str
    timestamp: datetime
    light: float
    humidity: float
    temperature: float

class DeskEnvironmentService:
    def __init__(self, db: Database, integration: DeskEnvironmentIntegration):
        self.db = db
        self.integration = integration

    async def get_desk_environment_data(self, desk_id: str) -> EnvironmentData:
        env_data = await self.db.env_data.find({"desk_id": desk_id})({"timestamp": -1}).limit(1)
        if env_data is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'No env_data entries for desk with ID {desk_id}'
            )

class DeskEnvironmentIntegration:
    async def send_event(self, topic: str, key: str, value: str):
        raise NotImplementedError
    
    

