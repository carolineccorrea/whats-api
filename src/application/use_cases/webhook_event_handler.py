from typing import Dict, Any
from src.domain.interfaces.message_service import IMessageService
from src.domain.interfaces.websocket_manager import IWebSocketManager
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class WebhookEventHandler:
    """
    Handler para processar eventos do WAHA em tempo real.
    
    Eventos suportados:
    - message: Nova mensagem recebida
    - message.status: Mudança de status de entrega/leitura
    - session.status: Mudança no status da sessão
    """
    
    def __init__(self, 
                 message_service: IMessageService, 
                 websocket_manager: IWebSocketManager):
        self.message_service = message_service
        self.websocket_manager = websocket_manager

    async def handle_event(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        """Processa evento recebido do WAHA"""
        try:
            event_type = event_data.get("event", "unknown")
            session = event_data.get("session", "default")
            
            logger.info(f"📡 Webhook recebido: evento={event_type}, session={session}")
            logger.debug(f"   Dados: {event_data}")
            
            # Rotear evento para handler específico
            if event_type == "message":
                await self._handle_message(event_data)
            elif event_type == "message.status":
                await self._handle_message_status(event_data)
            elif event_type == "session.status":
                await self._handle_session_status(event_data)
            else:
                logger.warning(f"⚠️ Evento desconhecido: {event_type}")
            
            # Transmitir evento para todos os clientes WebSocket
            await self.websocket_manager.broadcast_json({
                "event": event_type,
                "session": session,
                "data": event_data,
                "timestamp": datetime.now().isoformat()
            })
            
            return {"status": "ok", "message": "Evento processado com sucesso"}

        except Exception as e:
            logger.error(f"❌ Erro ao processar webhook: {str(e)}", exc_info=True)
            # Retornar 200 OK mesmo com erro para não fazer o WAHA reenviar
            return {"status": "error", "message": str(e)}

    async def _handle_message(self, event_data: Dict[str, Any]):
        """Processa novo evento de mensagem"""
        try:
            session = event_data.get("session", "default")
            chat_id = event_data.get("chatId")
            from_user = event_data.get("from")
            message_id = event_data.get("messageId")
            body = event_data.get("body", "")
            from_me = event_data.get("fromMe", False)
            timestamp = event_data.get("timestamp")
            
            # Log da mensagem
            direction = "📤 Saída" if from_me else "📨 Entrada"
            logger.info(f"{direction}: [{session}] {from_user[:20]}... - {body[:50]}...")
            
            if not from_me:
                # Mensagem recebida de um usuário
                logger.info(f"💬 Mensagem recebida de {from_user}")
                
                # Aqui você pode:
                # 1. Salvar no banco de dados
                # 2. Acionar bots/IA
                # 3. Enviar notificações
                # 4. Processar comandos
                
            else:
                # Mensagem enviada pelo sistema
                logger.info(f"✅ Mensagem enviada para {chat_id}")
                
        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {str(e)}", exc_info=True)

    async def _handle_message_status(self, event_data: Dict[str, Any]):
        """Processa mudança de status de mensagem"""
        try:
            message_id = event_data.get("messageId")
            status = event_data.get("status")
            
            status_emoji = {
                "pending": "⏳",
                "sent": "📤",
                "received": "✓",
                "read": "✓✓",
                "play": "▶️",
                "error": "❌"
            }
            
            emoji = status_emoji.get(status, "❓")
            logger.info(f"{emoji} Status da mensagem {message_id}: {status}")
            
        except Exception as e:
            logger.error(f"Erro ao processar status: {str(e)}", exc_info=True)

    async def _handle_session_status(self, event_data: Dict[str, Any]):
        """Processa mudança de status da sessão"""
        try:
            session = event_data.get("session", "default")
            status = event_data.get("status")
            
            status_emoji = {
                "STARTING": "🚀",
                "WORKING": "✅",
                "READY": "🟢",
                "FAILED": "❌",
                "STOPPED": "🛑"
            }
            
            emoji = status_emoji.get(status, "❓")
            logger.info(f"{emoji} Status da sessão {session}: {status}")
            
        except Exception as e:
            logger.error(f"Erro ao processar status da sessão: {str(e)}", exc_info=True)

