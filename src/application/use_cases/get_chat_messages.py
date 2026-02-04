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
            Lista de mensagens ordenada cronologicamente
            
        Raises:
            Exception: Se houver erro na busca
        """
        logger.info(f"🔍 Iniciando GetChatMessagesUseCase")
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
            return messages
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatMessagesUseCase: {str(e)}", exc_info=True)
            raise
