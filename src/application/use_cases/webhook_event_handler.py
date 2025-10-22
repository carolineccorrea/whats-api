from typing import Dict, Any
from src.domain.interfaces.message_service import IMessageService
from src.domain.interfaces.websocket_manager import IWebSocketManager
import logging

logger = logging.getLogger(__name__)

class WebhookEventHandler:
    def __init__(self, 
                 message_service: IMessageService, 
                 websocket_manager: IWebSocketManager):
        self.message_service = message_service
        self.websocket_manager = websocket_manager

    async def handle_event(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        print("[WebhookEventHandler] handle_event chamado! (print)")
        logger.info("[WebhookEventHandler] handle_event chamado!")
        try:
            logger.info(f"Event received in webhook: {event_data}")

            # Broadcast event to all WebSocket clients
            await self.websocket_manager.broadcast_json(event_data)

            # Se for evento de mensagem enviada pelo usuário, dispara envio para WhatsApp
            event_type = event_data.get("event")
            payload = event_data.get("payload", {})
            logger.info(f"[WebhookEventHandler] payload.fromMe = {payload.get('fromMe')} (type: {type(payload.get('fromMe'))})")
            if event_type == "message" and payload.get("fromMe"):
                session = event_data.get("session", "default")
                chat_id = payload.get("chatId")
                body = payload.get("body", "")
                if chat_id and body:
                    logger.info(f"[WebhookEventHandler] Enviando mensagem para WhatsApp: session={session}, chat_id={chat_id}, body={body}")
                    await self.message_service.send_text(session, chat_id, body)

            return {"status": "ok", "message": "Event received and broadcasted"}

        except Exception as e:
            logger.error(f"Error in webhook: {e}")
            raise

