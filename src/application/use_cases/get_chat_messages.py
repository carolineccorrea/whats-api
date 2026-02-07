"""
Use Case: Buscar Mensagens de um Chat
Responsabilidade: Orquestrar a busca de mensagens com limite configurável
"""
from typing import List, Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chat_messages_usecase")


class GetChatMessagesUseCase:
    """Busca mensagens de um chat específico."""

    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service

    async def execute(
        self,
        session: str,
        chat_id: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Busca mensagens de um chat.

        Args:
            session: Nome da sessão
            chat_id: ID do chat
            limit: Limite de mensagens (padrão: 100)

        Returns:
            Lista de mensagens ordenada por timestamp (desc - mais recente primeiro)

        Raises:
            Exception: Se houver erro na busca
        """
        logger.info("🔍 Iniciando GetChatMessagesUseCase")
        logger.info(f"   Session: {session}")
        logger.info(f"   Chat ID: {chat_id}")
        logger.info(f"   Limit: {limit}")

        try:
            messages = await self.whatsapp_service.get_messages(
                session=session,
                chat_id=chat_id,
                limit=limit
            )

            logger.info(f"✅ GetChatMessagesUseCase retornou {len(messages)} mensagens")
            
            # Log de debug para verificar ordenação
            if messages and len(messages) > 0:
                first_msg = messages[0]
                last_msg = messages[-1]
                logger.debug(f"   Primeira mensagem (timestamp): {first_msg.get('timestamp', 0)}")
                logger.debug(f"   Última mensagem (timestamp): {last_msg.get('timestamp', 0)}")
            
            return messages

        except Exception as e:
            logger.error(f"❌ Erro em GetChatMessagesUseCase: {str(e)}", exc_info=True)
            raise
