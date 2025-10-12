from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.websocket.websocket_manager import manager
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["webhook"])

# Initialize services
message_service = WAHAMessageService()

# Initialize use cases
webhook_handler = WebhookEventHandler(message_service, manager)

@router.post("/webhook")
async def receive_webhook(request: Request):
    """
    Webhook to receive events from WhatsApp via WAHA (e.g., new messages).
    Received events are broadcasted to all connected WebSocket clients.
    """
    data = await request.json()
    return await webhook_handler.handle_event(data)

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    try:
        await manager.connect(websocket)
        while True:
            try:
                # Wait for messages from the client
                data = await websocket.receive_json()
                # You can handle client messages here if needed
                logger.info(f"Received message from client: {data}")
            except WebSocketDisconnect:
                await manager.disconnect(websocket)
                break
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await manager.disconnect(websocket)

@router.get("/sessions")
async def get_sessions():
    """Get active chat bot sessions"""
    return {"sessions": webhook_handler.get_sessions()}

@router.delete("/sessions/{chat_id}")
async def clear_session(chat_id: str):
    """Clear a specific chat bot session"""
    return webhook_handler.clear_session(chat_id)