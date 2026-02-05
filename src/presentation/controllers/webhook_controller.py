from fastapi import APIRouter, Request, HTTPException
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.websocket.websocket_manager import manager
import logging
import json
from datetime import datetime
from collections import deque
import uuid

logger = logging.getLogger(__name__)

router = APIRouter(tags=["🔔 Webhook & Messages"])

message_service = WAHAMessageService()

# Cache para eventos webhook em tempo real
webhook_events_cache = deque(maxlen=100)

# Cache para mensagens de teste
test_messages_cache = deque(maxlen=100)


@router.post("/webhook", summary="Receber Eventos WAHA")
async def receive_webhook(request: Request):
    """Webhook endpoint to receive events from WhatsApp via WAHA in real-time."""
    print("🔔 ===== WEBHOOK POST RECEIVED ===== 🔔")
    try:
        body = await request.body()
        print(f"✅ Body received: {len(body)} bytes")
        if not body or body.strip() == b'':
            raise HTTPException(status_code=400, detail="Request body is empty")
        
        event_data = await request.json()
        print(f"✅ JSON parsed: {event_data.get('event')}")
        
        event_type = event_data.get("event", "unknown")
        session_name = event_data.get("session", "default")
        payload = event_data.get("payload", {})
        timestamp = event_data.get("timestamp", int(datetime.now().timestamp() * 1000))
        
        print(f"📊 Event: {event_type}, Session: {session_name}, FromMe: {payload.get('fromMe')}")
        logger.info(f"Webhook received: event={event_type}, session={session_name}")
        
        # Process message events (exclude messages from me)
        if event_type == "message" and not payload.get("fromMe", False):
            print(f"✅ CONDITION MET: Storing message!")
            message = {
                "id": payload.get("id", ""),
                "from": payload.get("from", ""),
                "to": payload.get("to", ""),
                "body": payload.get("body", ""),
                "timestamp": payload.get("timestamp", timestamp // 1000),
                "fromMe": False,
                "hasMedia": payload.get("hasMedia", False),
                "type": "webhook",
                "event_id": event_data.get("id", ""),
                "received_at": datetime.now().isoformat()
            }
            
            webhook_events_cache.append(message)
            print(f"✅ MESSAGE APPENDED! Cache size: {len(webhook_events_cache)}")
            logger.info(f"Message stored in cache. Total: {len(webhook_events_cache)}")
        
        elif event_type == "session.status":
            status = payload.get("status", "unknown")
            print(f"📊 Session status: {status}")
            logger.info(f"Session status changed: {status}")
        else:
            print(f"⚠️ Event type not message or session.status: {event_type}")

        # Encaminha o evento recebido para todos os clientes WebSocket conectados
        try:
            await manager.broadcast_json(event_data)
        except Exception as exc:
            logger.error(f"Erro ao transmitir evento via WebSocket: {exc}", exc_info=True)
        
        return {
            "status": "received",
            "event": event_type,
            "session": session_name,
            "timestamp": datetime.now().isoformat()
        }
    
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON in webhook: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid JSON")
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Webhook processing error")


@router.get("/webhook-events")
async def get_webhook_events():
    """Get webhook events cache status - utility endpoint for debugging."""
    return {
        "status": "ok",
        "webhook_cache_size": len(webhook_events_cache),
        "test_cache_size": len(test_messages_cache),
        "total": len(webhook_events_cache) + len(test_messages_cache),
        "note": "Use /api/sessions for actual WhatsApp session information"
    }


@router.post("/simulate-message")
async def simulate_incoming_message():
    """Simula uma mensagem recebida para testar o sistema."""
    current_timestamp = int(datetime.now().timestamp())
    
    test_message = {
        "id": f"test_{uuid.uuid4().hex[:20]}",
        "timestamp": current_timestamp,
        "from": "5521999999999@c.us",
        "fromMe": False,
        "to": "5521990760676@c.us",
        "body": f"TESTE SIMULADO - {datetime.now().strftime('%H:%M:%S')}",
        "hasMedia": False,
        "type": "test",
        "received_at": datetime.now().isoformat()
    }
    
    test_messages_cache.append(test_message)
    logger.info(f"Test message added to cache. Total: {len(test_messages_cache)}")
    
    return {
        "status": "ok",
        "message": "Test message created successfully!",
        "test_message_id": test_message["id"],
        "cache_size": len(test_messages_cache),
        "test_message": test_message
    }


@router.get("/webhook-messages")
async def get_webhook_messages(limit: int = 10):
    """Retorna as ultimas mensagens recebidas via webhook (debug utility)."""
    try:
        all_messages = list(webhook_events_cache) + list(test_messages_cache)
        
        all_messages.sort(
            key=lambda m: m.get("timestamp", 0), 
            reverse=True
        )
        
        final_messages = all_messages[:limit]
        
        logger.info(f"GET-MESSAGES: Returning {len(final_messages)} of {len(all_messages)} messages")
        
        return {
            "status": "ok",
            "count": len(final_messages),
            "messages": final_messages,
            "timestamp": datetime.now().isoformat(),
            "_debug": {
                "webhook_cache_size": len(webhook_events_cache),
                "test_cache_size": len(test_messages_cache),
                "total_available": len(all_messages)
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting messages: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "message": str(e),
            "count": 0,
            "messages": []
        }


@router.get("/cache-status")
async def cache_status():
    """Mostra estatisticas dos caches."""
    webhook_list = list(webhook_events_cache)
    test_list = list(test_messages_cache)
    
    webhook_list.sort(key=lambda m: m.get("timestamp", 0), reverse=True)
    test_list.sort(key=lambda m: m.get("timestamp", 0), reverse=True)
    
    return {
        "status": "ok",
        "webhook_cache": {
            "size": len(webhook_events_cache),
            "maxlen": webhook_events_cache.maxlen,
            "latest": webhook_list[0] if webhook_list else None
        },
        "test_cache": {
            "size": len(test_messages_cache),
            "maxlen": test_messages_cache.maxlen,
            "latest": test_list[0] if test_list else None
        },
        "total_messages": len(webhook_events_cache) + len(test_messages_cache),
        "timestamp": datetime.now().isoformat()
    }


@router.get("/ws-status")
async def websocket_status():
    """Mostra status das conexões WebSocket ativas."""
    return {
        "status": "ok",
        "active_connections": manager.get_connection_count(),
        "stats": manager.get_stats(),
        "timestamp": datetime.now().isoformat()
    }


@router.post("/test-websocket")
async def test_websocket_broadcast():
    """Envia uma mensagem de teste para todos os clientes WebSocket conectados."""
    current_timestamp = int(datetime.now().timestamp() * 1000)
    
    test_event = {
        "event": "message",
        "session": "default",
        "id": f"test_ws_{uuid.uuid4().hex[:12]}",
        "timestamp": current_timestamp,
        "payload": {
            "id": f"msg_test_{uuid.uuid4().hex[:12]}",
            "from": "5521999999999@c.us",
            "to": "5521990760676@c.us",
            "fromMe": False,
            "body": f"🧪 TESTE WEBSOCKET - {datetime.now().strftime('%H:%M:%S')}",
            "timestamp": current_timestamp // 1000,
            "hasMedia": False,
            "type": "chat"
        }
    }
    
    connections_before = manager.get_connection_count()
    
    try:
        await manager.broadcast_json(test_event)
        return {
            "status": "ok",
            "message": "Test event broadcast successfully!",
            "active_connections": connections_before,
            "event_sent": test_event,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error broadcasting test: {e}", exc_info=True)
        return {
            "status": "error",
            "message": str(e),
            "active_connections": connections_before
        }

