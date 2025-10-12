from fastapi import APIRouter, Request, HTTPException
from typing import Dict, Any
from src.application.use_cases.send_message import SendMessageUseCase
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["messages"])

# Initialize services
message_service = WAHAMessageService()

# Initialize use cases
send_message = SendMessageUseCase(message_service)

@router.post("/sendText")
async def send_text(request: Request):
    """Send text message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")
    text = data.get("text")

    if not chat_id or not text:
        raise HTTPException(status_code=400, detail="chatId and text are required")

    return await send_message.send_text(session, chat_id, text)

@router.post("/sendImage")
async def send_image(request: Request):
    """Send image message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await send_message.send_image(session, chat_id, data)

@router.post("/sendFile")
async def send_file(request: Request):
    """Send file"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await send_message.send_file(session, chat_id, data)

@router.post("/sendVoice")
async def send_voice(request: Request):
    """Send voice message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await send_message.send_voice(session, chat_id, data)

@router.post("/sendVideo")
async def send_video(request: Request):
    """Send video"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await send_message.send_video(session, chat_id, data)

@router.post("/sendLocation")
async def send_location(request: Request):
    """Send location"""
    data = await request.json()
    session = data.get("session", "default")

    return await send_message.send_location(session, data)

@router.post("/sendContact")
async def send_contact(request: Request):
    """Send contact"""
    data = await request.json()
    session = data.get("session", "default")

    return await send_message.send_contact(session, data)

@router.post("/sendLink")
async def send_link(request: Request):
    """Send link"""
    data = await request.json()
    session = data.get("session", "default")

    return await send_message.send_link(session, data)

@router.post("/sendButtons")
async def send_buttons(request: Request):
    """Send message with buttons (interactive)"""
    data = await request.json()
    session = data.get("session", "default")
    
    logger.info(f"Original payload received: {data}")
    return await send_message.send_buttons(session, data)

@router.post("/sendList")
async def send_list(request: Request):
    """Send message with list (interactive)"""
    data = await request.json()
    session = data.get("session", "default")

    return await send_message.send_list(session, data)