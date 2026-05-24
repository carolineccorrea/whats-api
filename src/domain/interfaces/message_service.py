from abc import ABC, abstractmethod
from typing import Any, Dict


class IMessageService(ABC):
    @abstractmethod
    async def send_text(self, session: str, chat_id: str, text: str) -> Dict[str, Any]:
        """Send text message"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_image(
        self, session: str, chat_id: str, image_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send image message"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_file(
        self, session: str, chat_id: str, file_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send file message"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_voice(
        self, session: str, chat_id: str, voice_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send voice message"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_video(
        self, session: str, chat_id: str, video_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send video message"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_location(self, session: str, location_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send location"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_contact(self, session: str, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send contact"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_link(self, session: str, link_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send link"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_buttons(self, session: str, button_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send buttons"""
        pass  # pragma: no cover

    @abstractmethod
    async def send_list(self, session: str, list_data: Dict[str, Any]) -> Dict[str, Any]:
        """Send list"""
        pass  # pragma: no cover
