"""
Use Case: Buscar Foto de um Chat
Responsabilidade: Orquestrar a busca de foto/avatar de um chat
"""
from typing import Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_chat_picture_usecase")


class GetChatPictureUseCase:
    """Busca foto/avatar de um chat."""
    
    def __init__(self, whatsapp_service: IWhatsAppService):
        self.whatsapp_service = whatsapp_service
    
    async def execute(
        self,
        session: str,
        chat_id: str
    ) -> Dict[str, Any]:
        """
        Busca foto de um chat.
        
        Args:
            session: Nome da sessão
            chat_id: ID do chat
            
        Returns:
            Dict contendo:
            - chatId: ID do chat
            - picture: Base64 da imagem (ou URL se disponível)
            - error: Mensagem de erro (se houver)
            
        Raises:
            Exception: Se houver erro na busca
        """
        logger.info(f"🔍 Iniciando GetChatPictureUseCase")
        logger.info(f"   Session: {session}")
        logger.info(f"   Chat ID: {chat_id}")
        
        try:
            picture = await self.whatsapp_service.get_chat_picture(
                session=session,
                chat_id=chat_id
            )
            
            if "picture" in picture:
                logger.info(f"✅ Foto do chat {chat_id} obtida com sucesso")
            else:
                logger.warning(f"⚠️ Nenhuma foto encontrada para chat {chat_id}")
            
            return picture
            
        except Exception as e:
            logger.error(f"❌ Erro em GetChatPictureUseCase: {str(e)}", exc_info=True)
            raise
