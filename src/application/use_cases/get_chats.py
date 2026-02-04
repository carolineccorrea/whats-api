"""
Use Case: Buscar Chats Simples
Responsabilidade: Orquestrar a busca de chats sem detalhes adicionais
"""
from typing import List, Dict, Any, Optional
from src.domain.entities.chat import Chat
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chats_usecase")


class GetChatsUseCase:
    """Busca chats simples com opções de ordenação."""
    
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def execute(
        self, 
        session: str = "default",
        sort_by: Optional[str] = None,
        order: str = "desc"
    ) -> List[Chat]:
        """
        Busca lista simples de chats.
        
        Args:
            session: Nome da sessão
            sort_by: Critério de ordenação (opcional)
            order: Direção de ordenação (asc/desc)
            
        Returns:
            Lista de chats
        """
        logger.info(f"🔍 Iniciando GetChatsUseCase para sessão: {session}")
        
        try:
            chats = await self.whatsapp_service.get_chats(
                session=session,
                sort_by=sort_by,
                order=order
            )
            
            logger.info(f"✅ GetChatsUseCase retornou {len(chats)} chats")
            return chats
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatsUseCase: {str(e)}", exc_info=True)
            raise
