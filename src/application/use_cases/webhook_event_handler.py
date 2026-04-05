import json
from datetime import datetime
from typing import Any, Dict

from typing import TYPE_CHECKING

from src.domain.interfaces.cache_repository import IMessageCacheRepository
from src.domain.interfaces.message_service import IMessageService
from src.domain.interfaces.websocket_manager import IWebSocketManager
from src.logger import get_logger

if TYPE_CHECKING:
    from src.infrastructure.repositories.whatsapp_data_repository import WhatsAppDataRepository

logger = get_logger("webhook_event_handler")


class WebhookEventHandler:
    """
    Handler para processar eventos do WAHA em tempo real.

    Eventos suportados:
    - message: Nova mensagem recebida
    - message.status: Mudança de status de entrega/leitura
    - session.status: Mudança no status da sessão
    """

    def __init__(
        self,
        message_service: IMessageService,
        websocket_manager: IWebSocketManager,
        message_cache: IMessageCacheRepository = None,
        data_repository: "WhatsAppDataRepository" = None,
    ):
        self.message_service = message_service
        self.websocket_manager = websocket_manager
        self.message_cache = message_cache
        self.data_repository = data_repository

    async def handle_event(self, event_data: Dict[str, Any]) -> Dict[str, str]:
        """Processa evento recebido do WAHA"""
        try:
            event_type = event_data.get("event", "unknown")
            session = event_data.get("session", "default")
            payload = event_data.get("payload", {})

            # Log detalhado do evento recebido
            logger.info(f"📨 WEBHOOK EVENT: type={event_type}, session={session}")
            logger.info(f"📦 PAYLOAD KEYS: {list(payload.keys()) if payload else 'EMPTY'}")

            if event_type == "message":
                logger.info(f"   chatId={payload.get('chatId')}")
                logger.info(f"   from={payload.get('from')}")
                logger.info(f"   body={str(payload.get('body', ''))[:100]}")
                logger.info(f"   fromMe={payload.get('fromMe')}")
                logger.info(f"   id={payload.get('id')}")
                logger.info(f"   timestamp={payload.get('timestamp')}")
                logger.info(f"   hasMedia={payload.get('hasMedia')}")
                logger.info(f"   type={payload.get('type')}")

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
            payload = event_data.get("payload", {})

            # Extrair dados do payload (estrutura correta do WAHA)
            chat_id = payload.get("chatId")
            from_user = payload.get("from")
            message_id = payload.get("id")
            body = payload.get("body", "")
            from_me = payload.get("fromMe", False)
            timestamp = payload.get("timestamp")

            # Log da mensagem
            direction = "📤 Saída" if from_me else "📨 Entrada"
            from_display = from_user[:20] if from_user else "Unknown"
            logger.info(f"{direction}: [{session}] {from_display}... - {body[:50]}...")

            # Salvar no Redis se temos message_cache e company_id
            # company_id vem do contexto/evento ou usa "default"
            logger.info(
                f"🔍 REDIS CHECK: message_cache={self.message_cache is not None}, chat_id={chat_id}"
            )
            if self.message_cache and chat_id:
                company_id = event_data.get("company_id", "default")
                message_data = {
                    "id": message_id,
                    "chatId": chat_id,
                    "from": from_user,
                    "body": body,
                    "timestamp": timestamp or int(datetime.now().timestamp()),
                    "fromMe": from_me,
                    "hasMedia": payload.get("hasMedia", False),
                    "type": payload.get("type", "chat"),
                }

                logger.info(f"💾 REDIS SAVE ATTEMPT: key=msg_history:{company_id}:{chat_id}")
                logger.info(
                    f"💾 REDIS PAYLOAD: {json.dumps(message_data, ensure_ascii=False)[:200]}"
                )

                saved = await self.message_cache.save_message(
                    company_id=company_id, chat_id=chat_id, message=message_data
                )

                if saved:
                    logger.info(f"✅ REDIS SAVE OK: mensagem salva para {chat_id}")
                else:
                    logger.warning(f"❌ REDIS SAVE FAIL: falha ao salvar para {chat_id}")
            else:
                logger.warning(
                    f"⚠️ REDIS SKIP: cache={'None' if not self.message_cache else 'OK'}, chat_id={chat_id}"
                )

            # Persistir chat no MongoDB para sobreviver a restarts do WAHA
            if self.data_repository and chat_id and chat_id != "status@broadcast":
                try:
                    notify_name = payload.get("_data", {}).get("notifyName") or payload.get("notifyName")
                    chat_entry = {
                        "id": chat_id,
                        "name": notify_name or (from_user.split("@")[0] if from_user else "Unknown"),
                        "isGroup": "@g.us" in str(chat_id),
                        "timestamp": timestamp or int(datetime.now().timestamp()),
                        "unreadCount": 0 if from_me else 1,
                        "lastMessage": {
                            "body": body,
                            "timestamp": timestamp or int(datetime.now().timestamp()),
                            "fromMe": from_me,
                            "hasMedia": payload.get("hasMedia", False),
                            "type": payload.get("type", "chat"),
                        },
                    }
                    await self.data_repository.upsert_single_chat(session, chat_entry)
                    logger.debug(f"💾 Chat persistido no MongoDB: {chat_id}")
                except Exception as repo_err:
                    logger.warning(f"⚠️ Erro ao persistir chat no MongoDB: {repo_err}")

            if not from_me:
                logger.info(f"💬 Mensagem recebida de {from_user}")
            else:
                logger.info(f"✅ Mensagem enviada para {chat_id}")

        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {str(e)}", exc_info=True)

    async def _handle_message_status(self, event_data: Dict[str, Any]):
        """Processa mudança de status de mensagem"""
        try:
            payload = event_data.get("payload", {})
            message_id = payload.get("id")
            status = payload.get("status") or event_data.get("status")  # fallback para event_data

            status_emoji = {
                "pending": "⏳",
                "sent": "📤",
                "received": "✓",
                "read": "✓✓",
                "play": "▶️",
                "error": "❌",
            }

            emoji = status_emoji.get(status, "❓")
            logger.info(f"{emoji} Status da mensagem {message_id}: {status}")

        except Exception as e:
            logger.error(f"Erro ao processar status: {str(e)}", exc_info=True)

    async def _handle_session_status(self, event_data: Dict[str, Any]):
        """Processa mudança de status da sessão"""
        try:
            session = event_data.get("session", "default")
            payload = event_data.get("payload", {})
            status = payload.get("status") or event_data.get("status")  # fallback para event_data

            status_emoji = {
                "STARTING": "🚀",
                "WORKING": "✅",
                "READY": "🟢",
                "FAILED": "❌",
                "STOPPED": "🛑",
            }

            emoji = status_emoji.get(status, "❓")
            logger.info(f"{emoji} Status da sessão {session}: {status}")

        except Exception as e:
            logger.error(f"Erro ao processar status da sessão: {str(e)}", exc_info=True)
