#!/usr/bin/env python3
import asyncio
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.infrastructure.adapters.waha_service import WAHAService
from src.logger import get_logger

# Configure logging
logger = get_logger("test_single_picture")

async def test_single_picture():
    """Test getting a picture for a single specific chat"""
    
    logger.info("="*60)
    logger.info("🧪 TESTE DE FOTO INDIVIDUAL - DEBUG DETALHADO")
    logger.info("="*60)
    
    # Initialize service
    service = WAHAService()
    
    # Test with a specific chat ID
    test_chat_id = "5521983213246@c.us"
    session = "default"
    
    logger.info(f"📱 Testando chat: {test_chat_id}")
    logger.info(f"🔧 Session: {session}")
    
    try:
        result = await service.get_chat_picture(session, test_chat_id)
        
        logger.info("="*60)
        logger.info("📊 RESULTADO FINAL:")
        logger.info(f"   Tipo: {type(result)}")
        logger.info(f"   Conteúdo: {result}")
        
        if isinstance(result, dict):
            if "picture" in result:
                pic_length = len(result["picture"]) if result["picture"] else 0
                logger.info(f"   ✅ Foto encontrada! Tamanho: {pic_length} caracteres")
            elif "error" in result:
                logger.error(f"   ❌ Erro reportado: {result['error']}")
            else:
                logger.warning(f"   ⚠️ Resultado inesperado: {result}")
        
        logger.info("="*60)
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Exceção durante teste: {str(e)}")
        import traceback
        logger.error(f"Stack trace: {traceback.format_exc()}")
        return {"error": str(e)}

if __name__ == "__main__":
    result = asyncio.run(test_single_picture())
    print("\n" + "="*60)
    print("RESULTADO FINAL:")
    print(result)
    print("="*60)