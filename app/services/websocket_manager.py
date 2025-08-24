import asyncio
import json
from typing import List, Dict, Any
from fastapi import WebSocket
import structlog

logger = structlog.get_logger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket client disconnected. Total: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error("Failed to send personal message", error=str(e))
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict[str, Any]):
        if not self.active_connections:
            return
        
        disconnected_clients = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error("Failed to broadcast message", error=str(e))
                disconnected_clients.append(connection)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            self.disconnect(client)
    
    async def send_order_update(self, order_update: Dict[str, Any]):
        """Send order status update to all connected clients"""
        message = {
            "type": "ORDER",
            **order_update
        }
        await self.broadcast(message)
    
    async def send_trade_update(self, trade_update: Dict[str, Any]):
        """Send trade update to all connected clients"""
        message = {
            "type": "TRADE",
            **trade_update
        }
        await self.broadcast(message)
    
    async def send_position_update(self, position_update: Dict[str, Any]):
        """Send position update to all connected clients"""
        message = {
            "type": "POSITION",
            **position_update
        }
        await self.broadcast(message)