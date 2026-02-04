"""
Use Case: Buscar Chats com Mensagens Paginadas
Responsabilidade: Orquestrar busca de chats com últimas mensagens de forma otimizada
"""
from typing import Dict, Any, Optional
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chats_with_messages_usecase")


class GetChatsWithMessagesUseCase:
    """Busca chats com mensagens de forma paginada e otimizada."""
    
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def execute(
        self,
        session: str = "default",
        page: int = 0,
        page_size: int = 20,
        sort_by: str = "smart",
        order: str = "desc",
        message_count: int = 5
    ) -> Dict[str, Any]:
        """
        Busca chats com últimas mensagens de forma paginada.
        
        Args:
            session: Nome da sessão (padrão: "default")
            page: Número da página (0-based, padrão: 0)
            page_size: Quantidade de chats por página (1-100, padrão: 20)
            sort_by: Critério de ordenação (smart, timestamp, unread, name, pinned)
            order: Direção de ordenação (asc/desc)
            message_count: Quantidade de mensagens por chat (1-50, padrão: 5)
            
        Returns:
            Dict contendo:
            - status: "success" ou "error"
            - data: Lista de chats com mensagens
            - error: Mensagem de erro (se status=="error")
            - error_type: Tipo de erro (se status=="error")
            - suggestion: Sugestão para resolver erro (opcional)
            - pagination: Info de paginação
            - sort_by: Critério usado
            - order: Ordem usada
            
        Example Response:
            {
                "status": "success",
                "data": [
                    {
                        "chat": {...},
                        "lastMessages": [...]
                    }
                ],
                "pagination": {
                    "page": 0,
                    "page_size": 20,
                    "total_chats": 150,
                    "total_pages": 8,
                    "has_next": True,
                    "has_previous": False,
                    "message_count_per_chat": 5
                },
                "sort_by": "smart",
                "order": "desc"
            }
        """
        logger.info(f"🔍 Iniciando GetChatsWithMessagesUseCase")
        logger.info(f"   Session: {session}")
        logger.info(f"   Paginação: página {page}, {page_size} chats/página")
        logger.info(f"   Sort: {sort_by} ({order})")
        logger.info(f"   Mensagens: {message_count} últimas por chat")
        
        try:
            result = await self.whatsapp_service.get_chats_with_messages(
                session=session,
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                order=order,
                message_count=message_count
            )
            
            if result.get("status") == "success":
                total_chats = result.get("pagination", {}).get("total_chats", 0)
                data_count = len(result.get("data", []))
                logger.info(f"✅ GetChatsWithMessagesUseCase retornou {data_count} chats (total: {total_chats})")
            else:
                error = result.get("error", "Unknown error")
                logger.warning(f"⚠️ GetChatsWithMessagesUseCase retornou erro: {error}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatsWithMessagesUseCase: {str(e)}", exc_info=True)
            raise
