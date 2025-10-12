from abc import ABC, abstractmethod
from typing import Dict, Any, Callable, Awaitable
from fastapi import WebSocket

class IWebSocketManager(ABC):
    @abstractmethod
    async def connect(self, websocket: WebSocket) -> None:
        """Connect a new WebSocket client"""
        pass

    @abstractmethod
    async def disconnect(self, websocket: WebSocket) -> None:
        """Disconnect a WebSocket client"""
        pass

    @abstractmethod
    async def broadcast_json(self, data: Dict[str, Any]) -> None:
        """Broadcast JSON data to all connected clients"""
        pass

    @abstractmethod
    def register_event_handler(self, event_type: str, handler: Callable[[Dict[str, Any]], Awaitable[None]]) -> None:
        """Register a handler for a specific event type"""
        pass