from abc import ABC, abstractmethod
from typing import Any, Dict, List


class ISessionService(ABC):
    @abstractmethod
    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new session"""
        pass

    @abstractmethod
    async def get_sessions(self) -> List[Dict[str, Any]]:
        """List all sessions"""
        pass

    @abstractmethod
    async def start_session(self, session_name: str) -> Dict[str, Any]:
        """Start a specific session"""
        pass

    @abstractmethod
    async def get_session_qr(self, session_name: str) -> Dict[str, Any]:
        """Get QR code for session authentication"""
        pass

    @abstractmethod
    async def get_status(self) -> Dict[str, Any]:
        """Get session status"""
        pass

    @abstractmethod
    async def stop_session(self) -> Dict[str, Any]:
        """Stop session"""
        pass

    @abstractmethod
    async def ping(self) -> Dict[str, Any]:
        """Check if WAHA is responding"""
        pass
