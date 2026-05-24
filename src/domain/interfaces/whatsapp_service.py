from abc import ABC, abstractmethod
from typing import Any, Dict, List

from src.domain.entities.chat import Chat


class IWhatsAppService(ABC):
    @abstractmethod
    async def get_chats(self, session: str) -> List[Chat]:
        """Get list of all chats"""
        pass  # pragma: no cover

    @abstractmethod
    async def get_chat_picture(self, session: str, chat_id: str) -> Dict[str, Any]:
        """Get picture for a specific chat"""
        pass  # pragma: no cover

    @abstractmethod
    async def get_contact(self, session: str, contact_id: str) -> Dict[str, Any]:
        """Get contact information (name, pushname, etc)"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_message(self, session: str, chat_id: str, message: str) -> Dict[str, Any]:
        """Send message to a chat"""
        pass  # pragma: no cover
