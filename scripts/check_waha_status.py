import httpx
import asyncio
import logging
import sys
import os

# Adiciona o diretório raiz ao path para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def check_waha_status():
    """Verifica se o WAHA está rodando e acessível"""
    base_url = settings.WAHA_BASE_URL
    api_key = settings.WAHA_API_KEY

    logger.info(f"WAHA Base URL: {base_url}")
    logger.info(f"API Key configured: {bool(api_key)}")

    headers = {"X-Api-Key": api_key} if api_key else {}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Teste 1: Ping
            logger.info("=== Testando ping ===")
            try:
                response = await client.get(f"{base_url}/api/ping", headers=headers)
                logger.info(f"Ping status: {response.status_code}")
                if response.status_code == 200:
                    logger.info("✅ WAHA está respondendo ao ping")
                else:
                    logger.error(f"❌ Ping falhou: {response.status_code}")
                    return False
            except Exception as e:
                logger.error(f"❌ Erro no ping: {e}")
                return False

            # Teste 2: Status da sessão
            logger.info("=== Testando status da sessão ===")
            try:
                response = await client.get(f"{base_url}/api/default/status", headers=headers)
                logger.info(f"Status response: {response.status_code}")
                if response.status_code == 200:
                    logger.info("✅ Sessão está ativa")
                    status_data = response.json()
                    logger.info(f"Status data: {status_data}")
                else:
                    logger.warning(f"⚠️ Status da sessão: {response.status_code}")
                    logger.info(f"Response: {response.text}")
            except Exception as e:
                logger.error(f"❌ Erro ao verificar status: {e}")
                return False

            # Teste 3: Listar chats
            logger.info("=== Testando listagem de chats ===")
            try:
                response = await client.get(f"{base_url}/api/default/chats", headers=headers)
                logger.info(f"Chats response status: {response.status_code}")
                if response.status_code == 200:
                    chats = response.json()
                    logger.info(f"✅ Encontrados {len(chats)} chats")
                    if len(chats) > 0:
                        logger.info(f"Primeiro chat: {chats[0]}")
                else:
                    logger.warning(f"⚠️ Erro ao listar chats: {response.status_code}")
                    logger.info(f"Response: {response.text}")
                    return False
            except Exception as e:
                logger.error(f"❌ Erro ao listar chats: {e}")
                return False

        return True

    except Exception as e:
        logger.error(f"❌ Erro geral: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(check_waha_status())
    if success:
        logger.info("🎉 WAHA está funcionando corretamente!")
    else:
        logger.error("💥 WAHA não está acessível ou tem problemas!")
