"""
Use Case: Buscar Chats com Detalhes Completos
Responsabilidade: Orquestrar a busca de chats com informações completas e ordenação
"""
from typing import List, Dict, Any, Optional
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chats_detailed_usecase")


class GetChatsDetailedUseCase:
    """Busca chats com dados completos e avançados."""
    
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def execute(
        self,
        session: str = "default",
        sort_by: str = "smart",
        order: str = "desc"
    ) -> List[Dict[str, Any]]:
        """
        Busca chats com dados completos.
        
        Args:
            session: Nome da sessão
            sort_by: Critério de ordenação (smart, timestamp, unread, name, pinned)
            order: Direção de ordenação (asc/desc)
            
        Returns:
            Lista de dicts com dados completos dos chats
            
        Raises:
            Exception: Se houver erro na busca
        """
        logger.info(f"🔍 Iniciando GetChatsDetailedUseCase")
        logger.info(f"   Session: {session}")
        logger.info(f"   Sort: {sort_by} ({order})")
        
        try:
            chats = await self.whatsapp_service.get_chats_detailed(
                session=session,
                sort_by=sort_by,
                order=order
            )
            
            logger.info(f"✅ GetChatsDetailedUseCase retornou {len(chats)} chats")
            return chats
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatsDetailedUseCase: {str(e)}", exc_info=True)
            raise
