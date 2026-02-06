from typing import Dict, Any
from src.domain.interfaces.message_service import IMessageService
from src.domain.interfaces.websocket_manager import IWebSocketManager
from src.infrastructure.cache.message_history_cache import MessageHistoryCache
import logging
from datetime import datetime
import json
import sys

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
                 websocket_manager: IWebSocketManager,
                 message_cache: MessageHistoryCache = None):
        self.message_service = message_service
        self.websocket_manager = websocket_manager
        self.message_cache = message_cache

    async def handle_event(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        """Processa evento recebido do WAHA"""
        try:
            sys.stderr.write("\n" + "="*80 + "\n")
            sys.stderr.write("🔍 WEBHOOK HANDLER CALLED!\n")
            sys.stderr.write("="*80 + "\n")
            sys.stderr.flush()
            
            event_type = event_data.get("event", "unknown")
            session = event_data.get("session", "default")
            
            sys.stderr.write(f"📡 Webhook recebido: evento={event_type}, session={session}\n")
            sys.stderr.write(f"🔍 ESTRUTURA COMPLETA DO EVENT_DATA:\n")
            sys.stderr.write(f"{json.dumps(event_data, indent=2, default=str)}\n")
            sys.stderr.write("="*80 + "\n\n")
            sys.stderr.flush()
            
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
            print(f"DEBUG: Transmitindo para WebSocket: {len(self.websocket_manager.active_connections)} clientes")
            # Estrutura exata do WAHA com 'payload' contendo os dados específicos do evento
            await self.websocket_manager.broadcast_json(event_data)
            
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
            from_display = from_user[:20] if from_user else "Unknown"
            logger.info(f"{direction}: [{session}] {from_display}... - {body[:50]}...")
            
            # Salvar no Redis se temos message_cache e company_id
            # company_id vem do contexto/evento ou usa "default"
            if self.message_cache and chat_id:
                company_id = event_data.get("company_id", "default")
                message_data = {
                    "id": message_id,
                    "chatId": chat_id,
                    "from": from_user,
                    "body": body,
                    "timestamp": timestamp or int(datetime.now().timestamp()),
                    "fromMe": from_me,
                    "hasMedia": event_data.get("hasMedia", False),
                    "type": event_data.get("type", "chat"),
                }
                
                saved = await self.message_cache.save_message(
                    company_id=company_id,
                    chat_id=chat_id,
                    message=message_data
                )
                
                if saved:
                    logger.debug(f"💾 Mensagem salva no Redis para {chat_id}")
                else:
                    logger.warning(f"⚠️ Falha ao salvar mensagem no Redis para {chat_id}")
            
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

