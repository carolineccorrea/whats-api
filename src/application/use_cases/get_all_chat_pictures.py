from typing import List, Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.domain.interfaces.cache_service import ICacheService
import asyncio
import logging

logger = logging.getLogger(__name__)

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
            chats = await self.whatsapp_service.get_chats(session)
            if not chats:
                return []

            # Create semaphore for concurrency control
            sem = asyncio.Semaphore(concurrency)

            async def fetch_picture_for(chat):
                chat_id = str(chat.id)
                
                # Check cache
                cached_data = await self.cache_service.get(chat_id)
                if cached_data:
                    expires_at, picture = cached_data
                    if expires_at > asyncio.get_event_loop().time():
                        logger.info(f"Cache hit for chat {chat_id}")
                        return {"chatId": chat_id, "picture": picture, "cached": True}

                # Get picture with concurrency control
                async with sem:
                    try:
                        picture = await self.whatsapp_service.get_chat_picture(session, chat_id)
                        
                        # Cache for 60 seconds
                        await self.cache_service.set(
                            chat_id, 
                            picture, 
                            60
                        )
                        
                        return {"chatId": chat_id, "picture": picture}
                    except Exception as e:
                        logger.error(f"Error fetching picture for chat {chat_id}: {e}")
                        return {"chatId": chat_id, "error": str(e)}

            # Fetch all pictures concurrently
            tasks = [fetch_picture_for(chat) for chat in chats]
            results = await asyncio.gather(*tasks)
            return results

        except Exception as e:
            logger.error(f"Error in GetAllChatPicturesUseCase: {e}")
            raise