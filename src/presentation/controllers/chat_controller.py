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

@router.get("/api/chats")
async def get_chats_endpoint(session: str = "default") -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        # Verifica o status da sessão antes de tentar obter os chats
        try:
            chats = await whatsapp_service.get_chats(session)
            return {"success": True, "chats": [chat.__dict__ for chat in chats]}
        except Exception as internal_err:
            logger.error(f"Error fetching chats: {internal_err}")
            # Retorna uma lista vazia em vez de falhar completamente
            return {"success": True, "chats": [], "warning": "Could not fetch chats, session may be initializing"}
    except Exception as e:
        logger.error(f"Error in get_chats_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/chats")
async def get_session_chats_endpoint(session: str) -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        # Verifica o status da sessão antes de tentar obter os chats
        try:
            chats = await whatsapp_service.get_chats(session)
            return {"success": True, "chats": [chat.__dict__ for chat in chats]}
        except Exception as internal_err:
            logger.error(f"Error fetching chats: {internal_err}")
            # Retorna uma lista vazia em vez de falhar completamente
            return {"success": True, "chats": [], "warning": "Could not fetch chats, session may be initializing"}

    except Exception as e:
        logger.error(f"Error in get_session_chats_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/messages/{chat_id}")
async def get_chat_messages_endpoint(session: str, chat_id: str, limit: int = 100) -> Dict[str, Any]:
    """
    Get messages from a specific chat.
    
    Parameters:
    - session: WhatsApp session identifier
    - chat_id: The chat ID to get messages from
    - limit: Maximum number of messages to return (default: 100)
    """
    try:
        messages = await whatsapp_service.get_messages(session, chat_id, limit)
        return {"success": True, "messages": messages}
    except Exception as e:
        logger.error(f"Error fetching messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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