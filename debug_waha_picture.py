import asyncio
import httpx
import logging
from src.config import settings

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

async def test_single_chat_picture():
    """Testa requisição direta para um chat específico"""
    chat_id = "5521990760676@c.us"  # Primeiro chat da lista
    session = "default"
    base_url = settings.WAHA_BASE_URL
    api_key = settings.WAHA_API_KEY

    headers = {"X-Api-Key": api_key} if api_key else {}

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # Teste 1: Verificar se o WAHA está online
            logger.info("=== Teste 1: Verificando se WAHA está online ===")
            response = await client.get(f"{base_url}/api/ping", headers=headers)
            logger.info(f"Ping status: {response.status_code}")
            if response.status_code != 200:
                logger.error("WAHA não está respondendo corretamente!")
                return

            # Teste 2: Verificar sessão
            logger.info("=== Teste 2: Verificando status da sessão ===")
            response = await client.get(f"{base_url}/api/{session}/status", headers=headers)
            logger.info(f"Status response: {response.status_code} - {response.text}")

            # Teste 3: Tentar obter foto do chat específico
            logger.info(f"=== Teste 3: Tentando obter foto do chat {chat_id} ===")
            url = f"{base_url}/api/{session}/chats/{chat_id}/picture"
            logger.info(f"URL: {url}")
            logger.info(f"Headers: {headers}")

            response = await client.get(url, headers=headers)

            logger.info(f"Response status: {response.status_code}")
            logger.info(f"Response headers: {dict(response.headers)}")
            logger.info(f"Response content length: {len(response.content)}")

            if response.status_code == 200:
                logger.info("=== SUCESSO: Chat tem imagem! ===")
                logger.info(f"Content-Type: {response.headers.get('content-type')}")
                logger.info(f"Primeiros 200 bytes: {response.content[:200]}")
            elif response.status_code == 404:
                logger.info("=== 404: Chat não tem imagem ===")
            else:
                logger.warning(f"=== Status inesperado: {response.status_code} ===")
                logger.info(f"Response text: {response.text}")

        except Exception as e:
            logger.error(f"Erro durante o teste: {e}")

if __name__ == "__main__":
    asyncio.run(test_single_chat_picture())
