from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException
from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.cache.memory_cache import InMemoryCache
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services
whatsapp_service = WAHAService()
cache_service = InMemoryCache()

# Initialize use cases
get_all_chat_pictures = GetAllChatPicturesUseCase(whatsapp_service, cache_service)

@router.get("/api/{session}/chats/pictures")
async def get_all_chat_pictures_endpoint(
    session: str = "default",
    concurrency: int = 5
) -> List[Dict[str, Any]]:
    """
    Get pictures for all chats.
    WARNING: This can generate many requests to WAHA - concurrency controls parallel requests.
    """
    try:
        return await get_all_chat_pictures.execute(session, concurrency)
    except Exception as e:
        logger.error(f"Error in get_all_chat_pictures_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))