import asyncio
import logging
import uuid

from pydantic import BaseModel, Field
from fastapi import WebSocket, HTTPException, status
from fastapi.websockets import WebSocketState
from fastapi.encoders import jsonable_encoder
from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)

class WebsocketEntity(BaseModel):
    id: str = Field(alias="_id")
    user_id: str

class ConnectionManager:
    websockets = {}
    lock = asyncio.Lock()

    async def get_connection(self, db, id):
        col = db.websockets
        websocket = col.find_one({"_id": id})
        if websocket is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Websocket with ID {id} not found")
        return websocket

    async def add_connection(self, db, websocket, user_id):
        col = db.websockets
        websocket_entity = WebsocketEntity(_id=str(uuid.uuid4()), user_id=user_id)
        websocket_entity = jsonable_encoder(websocket_entity)
        try:
            new_websocket_entity = col.insert_one(websocket_entity)
        except DuplicateKeyError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Websocket duplicate ID")
        
        connection_id = new_websocket_entity.inserted_id
        logger.info(f'new connection: {connection_id}')
        async with self.lock:
            self.websockets[connection_id] = websocket
        return connection_id
    
    async def remove_connection(self, db, connection_id):
        col = db.websockets
        delete_result = col.delete_one({"_id": connection_id})

        if delete_result.deleted_count == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Websocket with ID {connection_id} not found")
        
        logger.info(f'remove connection: {connection_id}')
        async with self.lock:
            websocket: WebSocket = self.websockets[connection_id]
            if websocket.application_state != WebSocketState.DISCONNECTED:
                await websocket.close()
            
            del self.websockets[connection_id]
    
    async def send_text(self, connection_id, value):
        async with self.lock:
            if not connection_id in self.websockets:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Websocket with ID {connection_id} not found")
        
            websocket = self.websockets[connection_id]
            await websocket.send_text(value)
    
    async def send_multicast_text(self, db, user_id, value):
        col = db.websockets
        connection_ids = [w['_id'] for w in col.find({"user_id": user_id})]

        if len(connection_ids) == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Websockets for user ID {user_id} not found")

        for connection_id in connection_ids:
            await self.send_text(connection_id, value)