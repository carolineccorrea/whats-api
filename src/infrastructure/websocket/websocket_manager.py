from typing import Set, Dict, Any, List, Callable, Awaitable
from fastapi import WebSocket
from src.domain.interfaces.websocket_manager import IWebSocketManager
import logging

logger = logging.getLogger(__name__)

class WebSocketManager(IWebSocketManager):
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.event_handlers: Dict[str, List[Callable[[Dict[str, Any]], Awaitable[None]]]] = {}

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"New WebSocket connection. Total connections: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Remaining connections: {len(self.active_connections)}")

    async def broadcast_json(self, data: Dict[str, Any]) -> None:
        """Broadcast JSON data to all connected clients"""
        disconnected = set()

        # Get event type and handlers
        event_type = data.get("event")
        if event_type and event_type in self.event_handlers:
            # Execute all handlers for this event type
            for handler in self.event_handlers[event_type]:
                try:
                    await handler(data)
                except Exception as e:
                    logger.error(f"Error in event handler for {event_type}: {e}")

        # Broadcast to all clients
        for connection in self.active_connections:
            try:
                await connection.send_json(data)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.add(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            self.active_connections.remove(connection)

    def register_event_handler(
        self, 
        event_type: str, 
        handler: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> None:
        """Register a handler for a specific event type"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
        logger.info(f"Registered new handler for event type: {event_type}")

# Global WebSocket manager instance
manager = WebSocketManager()