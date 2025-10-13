import asyncio
import logging
from src.infrastructure.adapters.waha_service import WAHAService
from src.logger import get_logger

logger = get_logger(__name__)

async def test_single_chat_picture():
    service = WAHAService()
    chat_id = "120363103621727875@g.us"  # usando um dos chat_ids do seu exemplo
    session = "default"

    try:
        # Testa obter foto de um único chat
        logger.info(f"Testando obter foto do chat {chat_id}")
        result = await service.get_chat_picture(session, chat_id)
        
        if "error" in result:
            logger.error(f"Erro ao obter foto: {result['error']}")
        elif "picture" in result:
            preview = result["picture"][:100] if len(result["picture"]) > 100 else result["picture"]
            logger.info(f"Foto obtida com sucesso. Preview do base64: {preview}...")
        else:
            logger.error(f"Resposta inesperada: {result}")
            
    except Exception as e:
        logger.error(f"Erro durante o teste: {e}", exc_info=True)

if __name__ == "__main__":
    asyncio.run(test_single_chat_picture())