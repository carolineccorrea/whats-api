from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException
from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("chat_controller")

router = APIRouter()

# Initialize services
whatsapp_service = WAHAService()
cache_service = get_cache_service()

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

@router.get("/api/{session}/chats/{chat_id}/picture")
async def get_single_chat_picture_endpoint(
    session: str,
    chat_id: str
) -> Dict[str, Any]:
    """
    Get picture for a specific chat - for debugging purposes.
    """
    try:
        result = await whatsapp_service.get_chat_picture(session, chat_id)
        return result
    except Exception as e:
        logger.error(f"Error in get_single_chat_picture_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))