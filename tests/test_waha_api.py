import asyncio
import httpx
import logging
from src.config import settings

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

async def test_waha_api():
    chat_id = "120363103621727875@g.us"  # usando o chat_id do seu exemplo
    session = "default"
    base_url = settings.WAHA_BASE_URL
    api_key = settings.WAHA_API_KEY

    headers = {"X-Api-Key": api_key} if api_key else {}
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Teste 1: Verificar se o serviço está online
        try:
            response = await client.get(f"{base_url}/api/ping")
            logger.info(f"Ping response: {response.status_code} - {response.text}")
        except Exception as e:
            logger.error(f"Error pinging WAHA: {e}")
            return

        # Teste 2: Listar chats disponíveis
        try:
            response = await client.get(
                f"{base_url}/api/{session}/chats",
                headers=headers
            )
            logger.info(f"Chats response status: {response.status_code}")
            logger.info(f"Chats content type: {response.headers.get('content-type')}")
            logger.info(f"First few chats: {str(response.json())[:500]}")
        except Exception as e:
            logger.error(f"Error getting chats: {e}")

        # Teste 3: Tentar obter foto do chat diretamente
        try:
            response = await client.get(
                f"{base_url}/api/{session}/chats/{chat_id}/picture",
                headers=headers
            )
            logger.info(f"Picture response status: {response.status_code}")
            logger.info(f"Picture headers: {dict(response.headers)}")
            logger.info(f"Picture content type: {response.headers.get('content-type')}")
            
            if response.status_code == 200:
                content = response.text[:100] if len(response.text) > 100 else response.text
                logger.info(f"Picture content preview: {content}...")
            else:
                logger.error(f"Error response: {response.text}")
        except Exception as e:
            logger.error(f"Error getting picture: {e}")

if __name__ == "__main__":
    asyncio.run(test_waha_api())