from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable, Dict

from fastapi import WebSocket


class IWebSocketManager(ABC):
    @abstractmethod
    async def connect(self, websocket: WebSocket) -> None:
        pass  # pragma: no cover

    @abstractmethod
    def disconnect(self, websocket: WebSocket) -> None:
        pass  # pragma: no cover

    @abstractmethod
    async def broadcast_json(self, data: Dict[str, Any]) -> None:
        """Broadcast JSON data to all connected clients"""
        pass  # pragma: no cover

    @abstractmethod
    def register_event_handler(
        self, event_type: str, handler: Callable[[Dict[str, Any]], Awaitable[None]]
    ) -> None:
        """Register a handler for a specific event type"""
        pass  # pragma: no cover
