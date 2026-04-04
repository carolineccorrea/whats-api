from typing import Any, Dict

from src.domain.interfaces.message_service import IMessageService


class SendMessageUseCase:
    def __init__(self, message_service: IMessageService):
        self.message_service = message_service

    async def send_text(self, session: str, chat_id: str, text: str) -> Dict[str, Any]:
        return await self.message_service.send_text(session, chat_id, text)

    async def send_image(
        self, session: str, chat_id: str, image_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        return await self.message_service.send_image(session, chat_id, image_data)

    async def send_file(
        self, session: str, chat_id: str, file_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        return await self.message_service.send_file(session, chat_id, file_data)

    async def send_voice(
        self, session: str, chat_id: str, voice_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        return await self.message_service.send_voice(session, chat_id, voice_data)

    async def send_video(
        self, session: str, chat_id: str, video_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        return await self.message_service.send_video(session, chat_id, video_data)

    async def send_location(self, session: str, location_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.message_service.send_location(session, location_data)

    async def send_contact(self, session: str, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.message_service.send_contact(session, contact_data)

    async def send_link(self, session: str, link_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.message_service.send_link(session, link_data)

    async def send_buttons(self, session: str, button_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.message_service.send_buttons(session, button_data)

    async def send_list(self, session: str, list_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.message_service.send_list(session, list_data)
