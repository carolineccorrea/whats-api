import httpx
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_single_picture():
    """Testa o endpoint de uma única imagem"""
    chat_id = "5521990760676@c.us"
    url = f"http://localhost:8000/api/default/chats/{chat_id}/picture"

    logger.info(f"Testando endpoint: {url}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            logger.info(f"Status code: {response.status_code}")
            logger.info(f"Response: {response.text}")

    except Exception as e:
        logger.error(f"Erro ao fazer requisição: {e}")

if __name__ == "__main__":
    asyncio.run(test_single_picture())
