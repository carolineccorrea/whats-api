import httpx
import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_single_chat():
    """Testa um único chat para ver a resposta completa do WAHA"""
    chat_id = "5521990760676@c.us"  # Primeiro chat da sua lista

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # Fazer requisição direta para o WAHA
            logger.info(f"Testando chat {chat_id} diretamente no WAHA...")
            response = await client.get(
                f"http://localhost:3000/api/default/chats/{chat_id}/picture",
                headers={"X-Api-Key": "f1415a892fd9406053d34a62424d0e6da189f3e0aab95a27c28b704fb60e1682d423b93e3cd1e3cf804c732226854069f06e14e774a4bcdbe3dfe93e0c0f0297"}
            )

            logger.info(f"WAHA Response Status: {response.status_code}")
            logger.info(f"WAHA Content-Type: {response.headers.get('content-type')}")
            logger.info(f"WAHA Content-Length: {response.headers.get('content-length')}")
            logger.info(f"WAHA Response Preview: {response.text[:200]}")

            if response.status_code == 200:
                logger.info("✅ WAHA retornou 200 OK")
                if 'image/' in response.headers.get('content-type', ''):
                    logger.info("✅ Content-Type indica imagem")
                else:
                    logger.warning(f"⚠️ Content-Type não indica imagem: {response.headers.get('content-type')}")

                # Verificar se é uma imagem válida
                content = response.content
                if content.startswith(b'\xff\xd8\xff'):
                    logger.info("✅ Conteúdo é JPEG válido")
                elif content.startswith(b'\x89PNG'):
                    logger.info("✅ Conteúdo é PNG válido")
                elif len(content) > 0:
                    logger.info(f"⚠️ Conteúdo existe mas não é imagem reconhecida. Tamanho: {len(content)} bytes")
                else:
                    logger.error("❌ Resposta vazia")
            else:
                logger.error(f"❌ WAHA retornou erro {response.status_code}")

        except Exception as e:
            logger.error(f"Erro na requisição: {e}")

if __name__ == "__main__":
    asyncio.run(test_single_chat())
