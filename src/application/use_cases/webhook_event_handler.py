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
        self.user_sessions = {}  # Session storage for chat bot

    async def handle_event(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        """Handle webhook events from WAHA"""
        try:
            logger.info(f"Event received in webhook: {event_data}")

            # Broadcast event to all WebSocket clients
            await self.websocket_manager.broadcast_json(event_data)

            # Handle message events for chat bot
            event_type = event_data.get("event")
            if event_type == "message":
                await self._handle_message_event(event_data)

            return {"status": "ok", "message": "Event received and broadcasted"}

        except Exception as e:
            logger.error(f"Error in webhook: {e}")
            raise

    async def _handle_message_event(self, event_data: Dict[str, Any]) -> None:
        """Handle message events for chat bot"""
        try:
            chat_id = event_data.get("chatId")
            sender = event_data.get("from")
            body = event_data.get("body", "").strip().lower()

            if not chat_id or not sender:
                logger.error("Invalid message data: missing chatId or sender")
                return

            etapa = self.user_sessions.get(chat_id, "inicio")

            if etapa == "inicio":
                await self.message_service.send_text(
                    "default",
                    chat_id,
                    "Olá! Como você está se sentindo hoje?\n\nResponda com 'bem' ou 'mal'"
                )
                self.user_sessions[chat_id] = "sentimento"
            
            elif etapa == "sentimento":
                if body == "bem":
                    resposta = "Ótimo! Estamos felizes que esteja bem.\nDe 1 a 10, como avalia o atendimento?"
                    self.user_sessions[chat_id] = "avaliacao"
                elif body == "mal":
                    resposta = "Poxa que pena! Irei te encaminhar agora.\nDe 1 a 10, como avalia o atendimento?"
                    self.user_sessions[chat_id] = "avaliacao"
                else:
                    resposta = "Por favor, responda apenas com 'bem' ou 'mal'."
                await self.message_service.send_text("default", chat_id, resposta)

            elif etapa == "avaliacao":
                if body.isdigit() and 1 <= int(body) <= 10:
                    resposta = "Chat finalizado. Obrigado pela sua resposta!"
                    self.user_sessions.pop(chat_id, None)
                else:
                    resposta = "Por favor, envie um número de 1 a 10."
                await self.message_service.send_text("default", chat_id, resposta)

        except Exception as e:
            logger.error(f"Error handling message event: {e}")
            raise

    def get_sessions(self) -> Dict[str, str]:
        """Get active chat bot sessions"""
        return self.user_sessions

    def clear_session(self, chat_id: str) -> Dict[str, str]:
        """Clear a specific chat bot session"""
        self.user_sessions.pop(chat_id, None)
        return {"status": "cleared"}