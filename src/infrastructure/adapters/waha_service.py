from typing import List, Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.domain.entities.chat import Chat
from src.infrastructure.adapters.waha_client import WAHAClient

class WAHAService(IWhatsAppService):
    def __init__(self):
        self.client = WAHAClient()

    async def get_chats(self, session: str) -> List[Chat]:
        response = await self.client.request("GET", f"/api/{session}/chats")
        
        if not isinstance(response, list):
            raise ValueError(f"Unexpected response type: {type(response)}")
        
        return [
            Chat(
                id=str(chat["id"]),
                name=chat.get("name"),
            )
            for chat in response
            if isinstance(chat, dict) and "id" in chat
        ]

    async def get_chat_picture(self, session: str, chat_id: str) -> Dict[str, Any]:
        return await self.client.request(
            "GET", 
            f"/api/{session}/chats/{chat_id}/pic"
        )

    async def send_message(self, session: str, chat_id: str, message: str) -> Dict[str, Any]:
        return await self.client.request(
            "POST",
            "/api/sendText",
            {
                "chatId": chat_id,
                "text": message,
                "session": session
            }
        )