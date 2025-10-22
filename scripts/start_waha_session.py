import asyncio
import httpx
import logging
import sys
import os

# Adiciona o diretório raiz ao path para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

async def start_waha_session():
    base_url = settings.WAHA_BASE_URL
    api_key = settings.WAHA_API_KEY
    session = "default"

    headers = {"X-Api-Key": api_key} if api_key else {}
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Primeiro, vamos verificar o status atual da sessão
        try:
            response = await client.get(
                f"{base_url}/api/sessions",
                headers=headers
            )
            logger.info(f"Sessions status: {response.status_code}")
            logger.info(f"Sessions response: {response.text}")
        except Exception as e:
            logger.error(f"Error checking sessions: {e}")
            return

        # Agora vamos tentar iniciar a sessão
        try:
            response = await client.post(
                f"{base_url}/api/sessions/start",
                json={"name": session},
                headers=headers
            )
            logger.info(f"Start session response: {response.status_code}")
            logger.info(f"Start session content: {response.text}")
        except Exception as e:
            logger.error(f"Error starting session: {e}")

if __name__ == "__main__":
    asyncio.run(start_waha_session())