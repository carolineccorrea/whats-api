#!/usr/bin/env python3
import asyncio
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.config import settings
from src.infrastructure.adapters.waha_service import WAHAService
from src.logger import get_logger

# Configure logging
logger = get_logger("test_server_config")

async def test_server_config():
    """Test using exact server configuration"""
    
    logger.info("="*60)
    logger.info("🧪 TESTE COM CONFIGURAÇÃO DO SERVIDOR")
    logger.info("="*60)
    
    # Show configuration
    logger.info(f"🔧 WAHA_BASE_URL: {settings.WAHA_BASE_URL}")
    logger.info(f"🔧 WAHA_API_KEY: {'Configurada' if settings.WAHA_API_KEY else 'Não configurada'}")
    
    # Test connection first
    try:
        import httpx
        async with httpx.AsyncClient(timeout=10.0) as client:
            logger.info(f"📡 Testando conexão com {settings.WAHA_BASE_URL}/ping")
            response = await client.get(f"{settings.WAHA_BASE_URL}/ping")
            logger.info(f"✅ Ping response: {response.status_code} - {response.text[:100]}")
    except Exception as e:
        logger.error(f"❌ Erro na conexão: {e}")
        return {"error": f"Connection failed: {e}"}
    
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
        logger.info("📊 RESULTADO:")
        if isinstance(result, dict):
            if "picture" in result:
                pic_length = len(result["picture"]) if result["picture"] else 0
                logger.info(f"   ✅ Foto: {pic_length} caracteres")
                # Show first 100 chars of base64
                if result["picture"]:
                    preview = result["picture"][:100] + "..."
                    logger.info(f"   Preview: {preview}")
            elif "error" in result:
                logger.error(f"   ❌ Erro: {result['error']}")
            else:
                logger.warning(f"   ⚠️ Resultado inesperado: {result}")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Exceção: {str(e)}")
        import traceback
        logger.error(f"Stack trace: {traceback.format_exc()}")
        return {"error": str(e)}

if __name__ == "__main__":
    result = asyncio.run(test_server_config())
    print("\n" + "="*60)
    print("RESULTADO FINAL:")
    if isinstance(result, dict) and "picture" in result:
        pic_len = len(result["picture"]) if result["picture"] else 0
        print(f"SUCCESS: Picture with {pic_len} characters")
    else:
        print(result)
    print("="*60)