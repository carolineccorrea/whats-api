from typing import Dict, Any
from src.domain.interfaces.message_service import IMessageService
from src.infrastructure.adapters.waha_client import WAHAClient
import logging

logger = logging.getLogger(__name__)

class WAHAMessageService(IMessageService):
    def __init__(self):
        self.client = WAHAClient()

    async def send_text(self, session: str, chat_id: str, text: str) -> Dict[str, Any]:
        return await self.client.request(
            "POST",
            "/api/sendText",
            {"chatId": chat_id, "text": text, "session": session}
        )

    async def send_image(self, session: str, chat_id: str, image_data: Dict[str, Any]) -> Dict[str, Any]:
        image_data["session"] = session
        return await self.client.request("POST", "/api/sendImage", image_data)

    async def send_file(self, session: str, chat_id: str, file_data: Dict[str, Any]) -> Dict[str, Any]:
        file_data["session"] = session
        return await self.client.request("POST", "/api/sendFile", file_data)

    async def send_voice(self, session: str, chat_id: str, voice_data: Dict[str, Any]) -> Dict[str, Any]:
        voice_data["session"] = session
        return await self.client.request("POST", "/api/sendVoice", voice_data)

    async def send_video(self, session: str, chat_id: str, video_data: Dict[str, Any]) -> Dict[str, Any]:
        video_data["session"] = session
        return await self.client.request("POST", "/api/sendVideo", video_data)

    async def send_location(self, session: str, location_data: Dict[str, Any]) -> Dict[str, Any]:
        location_data["session"] = session
        return await self.client.request("POST", "/api/sendLocation", location_data)

    async def send_contact(self, session: str, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        contact_data["session"] = session
        return await self.client.request("POST", "/api/sendContact", contact_data)

    async def send_link(self, session: str, link_data: Dict[str, Any]) -> Dict[str, Any]:
        link_data["session"] = session
        return await self.client.request("POST", "/api/sendLink", link_data)

    async def send_buttons(self, session: str, button_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle button messages with fallback to text if buttons are not supported"""
        try:
            if not button_data.get("chatId"):
                raise ValueError("chatId is required")
            
            if not button_data.get("body") and not button_data.get("message"):
                raise ValueError("body or message is required")

            # Create text message as fallback
            text_message = button_data.get("body", "") or button_data.get("message", "")
            buttons_list = button_data.get("buttons", [])

            if buttons_list and isinstance(buttons_list, list):
                text_message += "\n\nAvailable options:"
                for idx, button in enumerate(buttons_list):
                    button_text = ""
                    if isinstance(button, dict) and "text" in button:
                        button_text = str(button["text"])
                    elif button is not None:
                        button_text = str(button)
                        
                    if button_text:
                        text_message += f"\n{idx + 1}. {button_text}"

            return await self.send_text(
                session=session,
                chat_id=button_data["chatId"],
                text=text_message
            )
        except Exception as e:
            logger.error(f"Error processing buttons: {e}")
            raise

    async def send_list(self, session: str, list_data: Dict[str, Any]) -> Dict[str, Any]:
        list_data["session"] = session
        return await self.client.request("POST", "/api/sendList", list_data)

    async def get_recent_messages(self, chat_id: str = None, limit: int = 10) -> list:
        try:
            params = {"chatId": chat_id or "5521990760676@c.us", "limit": limit}
            response = await self.client.request("GET", "/api/messages", params=params)
            
            if not isinstance(response, list):
                return []
            
            received = []
            for msg in response:
                if msg.get("fromMe", False):
                    continue
                if msg.get("type") in ["e2e_notification", "notification"]:
                    continue
                if msg.get("body", "").strip() or msg.get("hasMedia"):
                    received.append(msg)
            
            logger.info(f"[WAHA] Got {len(received)} received messages")
            return received[:limit]
        except Exception as e:
            logger.error(f"[WAHA] Error: {e}")
            return []