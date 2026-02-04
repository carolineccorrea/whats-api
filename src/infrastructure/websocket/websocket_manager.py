from typing import Set, Dict, Any, List, Callable, Awaitable
from fastapi import WebSocket
from starlette.websockets import WebSocketState
from src.domain.interfaces.websocket_manager import IWebSocketManager
import logging
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)

class WebSocketManager(IWebSocketManager):
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.active_connection_ids: Dict[WebSocket, str] = {}  # Track client_id per connection
        self.event_handlers: Dict[str, List[Callable[[Dict[str, Any]], Awaitable[None]]]] = {}
        self._connection_times: Dict[WebSocket, datetime] = {}

    async def connect(self, websocket: WebSocket, client_id: str = "anonymous") -> None:
        try:
            await websocket.accept()
            self.active_connections.add(websocket)
            self.active_connection_ids[websocket] = client_id

            self._connection_times[websocket] = datetime.utcnow()
            logger.info(f"✅ New WebSocket connection. Total connections: {len(self.active_connections)}")
        except Exception as e:
            logger.error(f"❌ Error accepting WebSocket connection: {e}")
            raise

    async def disconnect(self, client_id: str) -> None:
        # Encontra o websocket pelo client_id e remove
        websocket_to_remove = None
        for ws, cid in self.active_connection_ids.items():
            if cid == client_id:
                websocket_to_remove = ws
                break
        
        if websocket_to_remove:
            self.active_connections.discard(websocket_to_remove)
            self.active_connection_ids.pop(websocket_to_remove, None)
            self._connection_times.pop(websocket_to_remove, None)
            logger.info(f"🔌 WebSocket disconnected (client_id={client_id}). Remaining connections: {len(self.active_connections)}")
        else:
            logger.warning(f"⚠️ Client {client_id} not found in active connections")

    async def broadcast_json(self, data: Dict[str, Any]) -> None:
        """Broadcast JSON data to all connected clients"""
        if not self.active_connections:
            logger.debug("📭 No active WebSocket connections to broadcast to")
            return
            
        disconnected = set()
        event_type = data.get("event", "unknown")
        
        logger.info(f"📡 Broadcasting event '{event_type}' to {len(self.active_connections)} clients")

        # Get event type and handlers
        if event_type and event_type in self.event_handlers:
            # Execute all handlers for this event type
            for handler in self.event_handlers[event_type]:
                try:
                    await handler(data)
                except Exception as e:
                    logger.error(f"Error in event handler for {event_type}: {e}")

        # Broadcast to all clients with connection state check
        for connection in list(self.active_connections):
            try:
                # Verificar se a conexão ainda está ativa
                if connection.client_state != WebSocketState.CONNECTED:
                    logger.warning(f"⚠️ Connection not in CONNECTED state, marking for removal")
                    disconnected.add(connection)
                    continue
                    
                await asyncio.wait_for(
                    connection.send_json(data),
                    timeout=5.0  # Timeout de 5 segundos para envio
                )
                logger.debug(f"✅ Successfully sent to client")
            except asyncio.TimeoutError:
                logger.error(f"⏰ Timeout sending to WebSocket client")
                disconnected.add(connection)
            except Exception as e:
                logger.error(f"❌ Error broadcasting to client: {e}")
                disconnected.add(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            self.active_connections.discard(connection)
            self._connection_times.pop(connection, None)
            logger.info(f"🧹 Cleaned up disconnected client. Remaining: {len(self.active_connections)}")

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

    def get_connection_count(self) -> int:
        """Return the number of active connections"""
        return len(self.active_connections)
    
    def get_stats(self) -> Dict[str, Any]:
        """Return statistics about WebSocket connections"""
        now = datetime.utcnow()
        connections_info = []
        for ws, connected_at in self._connection_times.items():
            duration = (now - connected_at).total_seconds()
            connections_info.append({
                "connected_at": connected_at.isoformat(),
                "duration_seconds": round(duration, 2)
            })
        return {
            "active_connections": len(self.active_connections),
            "connections": connections_info,
            "registered_event_types": list(self.event_handlers.keys())
        }

# Global WebSocket manager instance
manager = WebSocketManager()