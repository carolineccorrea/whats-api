import asyncio
from typing import Any, Dict, List

from src.domain.interfaces.cache_service import ICacheService
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.logger import get_logger

logger = get_logger("get_all_chat_pictures")


class GetAllChatPicturesUseCase:
    def __init__(self, whatsapp_service: IWhatsAppService, cache_service: ICacheService):
        self.whatsapp_service = whatsapp_service
        self.cache_service = cache_service

    async def execute(self, session: str = "default", concurrency: int = 5) -> List[Dict[str, Any]]:
        """
        Get pictures for all chats with concurrency control and caching
        """
        try:
            # Get all chats
            logger.info("=" * 50)
            logger.info("🔄 Iniciando busca de fotos dos chats")
            logger.info(f"📊 Concorrência máxima: {concurrency}")
            logger.info("=" * 50)

            chats = await self.whatsapp_service.get_chats(session)
            if not chats:
                logger.warning("⚠️ Nenhum chat encontrado")
                return []

            total_chats = len(chats)
            logger.info(f"✨ Encontrados {total_chats} chats para processar")

            # Create semaphore for concurrency control
            sem = asyncio.Semaphore(concurrency)

            # Create rate limiter
            last_request_time = 0
            min_request_interval = 0.05  # 50ms entre requisições (aumentado throughput)

            # Contadores para estatísticas
            processed_count = 0
            success_count = 0
            error_count = 0

            processed_count = 0
            success_count = 0
            error_count = 0

            async def fetch_picture_for(chat):
                nonlocal last_request_time, processed_count, success_count, error_count

                # If chat.id contains the serialized format, try to extract it
                chat_id = chat.id
                if isinstance(chat_id, str):
                    try:
                        import json

                        chat_data = json.loads(chat_id.replace("'", '"'))
                        chat_id = chat_data.get("_serialized", chat_id)
                    except:
                        pass

                logger.info(f"🔄 Iniciando busca para chat {chat_id}")

                # Check cache first
                cache_key = f"chat_picture_{chat_id}"
                cached_picture = await self.cache_service.get(cache_key)
                if cached_picture:
                    logger.info(f"✅ Cache hit para chat {chat_id}")
                    processed_count += 1
                    success_count += 1
                    logger.info(
                        f"📊 Progresso: {processed_count}/{total_chats} ({success_count} sucesso, {error_count} erros)"
                    )
                    return {"chatId": chat_id, "picture": cached_picture}

                # Implement backoff delay
                delay = 0.5  # Start with 500ms delay
                max_retries = 3

                for attempt in range(max_retries):
                    try:
                        async with sem:  # Use semaphore for concurrency control
                            # Rate limiting
                            current_time = asyncio.get_event_loop().time()
                            time_since_last = current_time - last_request_time
                            if time_since_last < min_request_interval:
                                await asyncio.sleep(min_request_interval - time_since_last)

                            last_request_time = asyncio.get_event_loop().time()

                            logger.info(f"📥 Tentativa {attempt + 1} para chat {chat_id}")
                            result = await self.whatsapp_service.get_chat_picture(session, chat_id)

                            if result and "picture" in result:
                                # Cache successful result
                                await self.cache_service.set(
                                    cache_key, result["picture"], 3600
                                )  # Cache for 1 hour
                                logger.info(f"✅ Imagem obtida e cacheada para chat {chat_id}")
                                processed_count += 1
                                success_count += 1
                                logger.info(
                                    f"📊 Progresso: {processed_count}/{total_chats} ({success_count} sucesso, {error_count} erros)"
                                )
                                return result

                            if "error" in result:
                                logger.warning(
                                    f"⚠️ Erro reportado para chat {chat_id}: {result['error']}"
                                )
                                if attempt < max_retries - 1:
                                    logger.info(
                                        f"🔄 Aguardando {delay}s antes da próxima tentativa"
                                    )
                                    await asyncio.sleep(delay)
                                    delay *= 2
                                else:
                                    processed_count += 1
                                    error_count += 1
                                    logger.info(
                                        f"📊 Progresso: {processed_count}/{total_chats} ({success_count} sucesso, {error_count} erros)"
                                    )
                                    return result

                    except Exception as e:
                        logger.error(
                            f"❌ Tentativa {attempt + 1} falhou para chat {chat_id}: {str(e)}"
                        )
                        if attempt < max_retries - 1:
                            logger.info(f"🔄 Aguardando {delay}s antes da próxima tentativa")
                            await asyncio.sleep(delay)
                            delay *= 2
                        else:
                            processed_count += 1
                            error_count += 1
                            logger.info(
                                f"📊 Progresso: {processed_count}/{total_chats} ({success_count} sucesso, {error_count} erros)"
                            )
                            return {"chatId": chat_id, "error": str(e)}

                logger.warning(f"All attempts failed for chat {chat_id}")
                return {"chatId": chat_id, "error": "No picture available"}

            logger.info("=" * 50)
            logger.info(f"🚀 Iniciando processamento paralelo de {len(chats)} chats")
            logger.info("=" * 50)

            # Fetch all pictures concurrently
            tasks = [fetch_picture_for(chat) for chat in chats]
            results = await asyncio.gather(*tasks)

            # Log final statistics
            logger.info("=" * 50)
            logger.info("📊 Estatísticas finais:")
            logger.info(f"   Total processado: {processed_count}/{total_chats}")
            logger.info(f"   Sucessos: {success_count}")
            logger.info(f"   Erros: {error_count}")
            logger.info("=" * 50)

            return results

        except Exception as e:
            logger.error(f"Error in GetAllChatPicturesUseCase: {e}")
            raise
