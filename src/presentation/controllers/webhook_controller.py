from fastapi import APIRouter, Request, HTTPException
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.websocket.websocket_manager import manager
from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.infrastructure.cache.message_history_cache import get_message_history_cache
import logging
import json
from datetime import datetime
from collections import deque
import uuid

logger = logging.getLogger(__name__)

router = APIRouter(tags=["🔔 Webhook & Messages"])

message_service = WAHAMessageService()
message_cache = get_message_history_cache()  # Usar singleton para Redis
webhook_handler = WebhookEventHandler(
    message_service=message_service,
    websocket_manager=manager,
    message_cache=message_cache
)

# Cache para eventos webhook em tempo real (debug utility)
webhook_events_cache = deque(maxlen=100)


@router.post("/webhook", summary="Receber Eventos WAHA")
async def receive_webhook(request: Request):
    """
    Webhook endpoint para receber eventos do WAHA em tempo real.
    
    Processa:
    - Mensagens: salva no Redis + broadcast WebSocket
    - Status: valida sessão + broadcast WebSocket
    """
    logger.info("🔔 Webhook received")
    try:
        body = await request.body()
        if not body or body.strip() == b'':
            logger.warning("Empty webhook body")
            raise HTTPException(status_code=400, detail="Request body is empty")
        
        event_data = await request.json()
        event_type = event_data.get("event", "unknown")
        session_name = event_data.get("session", "default")
        
        logger.info(f"Processing: event={event_type}, session={session_name}")
        
        # Use WebhookEventHandler para processar (Redis + WebSocket)
        result = await webhook_handler.handle_event(event_data)
        
        # Cache para debug
        if event_type == "message":
            payload = event_data.get("payload", {})
            if not payload.get("fromMe", False):
                webhook_events_cache.append(event_data)
        
        return {
            "status": "received",
            "event": event_type,
            "session": session_name,
            "timestamp": datetime.now().isoformat()
        }
    
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Webhook processing error")



@router.get("/webhook-events")
async def get_webhook_events(limit: int = 10):
    """Get recent webhook events (debug only)."""
    events = list(webhook_events_cache)
    events.sort(key=lambda e: e.get("timestamp", 0), reverse=True)
    return {
        "status": "ok",
        "count": len(events[:limit]),
        "total": len(webhook_events_cache),
        "events": events[:limit]
    }


@router.get("/ws-status")
async def websocket_status():
    """WebSocket connection status."""
    return {
        "status": "ok",
        "active_connections": manager.get_connection_count(),
        "stats": manager.get_stats()
    }


@router.post("/test-websocket")
async def test_websocket_broadcast():
    """
    Envia um evento de teste para todos os clientes WebSocket.
    Use para validar conexão WebSocket sem precisar mandar mensagem WhatsApp real.
    """
    test_event = {
        "event": "message",
        "session": "default",
        "timestamp": int(datetime.now().timestamp() * 1000),
        "payload": {
            "id": f"test_{uuid.uuid4().hex[:12]}",
            "from": "5521999999999@c.us",
            "body": f"🧪 Test event - {datetime.now().strftime('%H:%M:%S')}",
            "fromMe": False,
            "hasMedia": False
        }
    }
    
    try:
        await manager.broadcast_json(test_event)
        return {
            "status": "success",
            "message": "Test event sent to WebSocket clients",
            "connections": manager.get_connection_count()
        }
    except Exception as e:
        logger.error(f"Test WebSocket error: {e}")
        return {"status": "error", "message": str(e)}

