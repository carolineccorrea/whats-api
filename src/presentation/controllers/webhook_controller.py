import json
import uuid
from collections import deque
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request

from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.repositories.message_cache_repository import get_message_cache_repository
from src.infrastructure.websocket.websocket_manager import manager
from src.logger import get_logger

logger = get_logger("webhook_controller")

router = APIRouter(tags=["🔔 Webhook & Messages"])

message_service = WAHAMessageService()
message_cache = get_message_cache_repository()

# Inicializar data_repository async (tenta; falha silenciosa se MongoDB indisponível)
_data_repository = None
try:
    import asyncio
    from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
except Exception:
    pass

webhook_handler = WebhookEventHandler(
    message_service=message_service,
    websocket_manager=manager,
    message_cache=message_cache,
    data_repository=None,  # Será atualizado no primeiro evento
)

async def _ensure_data_repository():
    """Garante que o data_repository seja inicializado antes de usar."""
    global _data_repository
    if _data_repository is None:
        try:
            from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
            _data_repository = await get_whatsapp_data_repository()
            webhook_handler.data_repository = _data_repository
            logger.info("✅ data_repository injetado no webhook_handler")
        except Exception as e:
            logger.warning(f"⚠️ MongoDB não disponível para webhook: {e}")
    return _data_repository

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
        if not body or body.strip() == b"":
            logger.warning("Empty webhook body")
            raise HTTPException(status_code=400, detail="Request body is empty")

        event_data = await request.json()
        event_type = event_data.get("event", "unknown")
        session_name = event_data.get("session", "default")

        logger.info(f"Processing: event={event_type}, session={session_name}")

        # Garantir que o data_repository está disponível
        await _ensure_data_repository()

        # Use WebhookEventHandler para processar (Redis + WebSocket + MongoDB)
        result = await webhook_handler.handle_event(event_data)
        logger.info(f"📋 HANDLER RESULT: {result}")

        # Cache para debug
        if event_type == "message":
            payload = event_data.get("payload", {})
            if not payload.get("fromMe", False):
                webhook_events_cache.append(event_data)

        # Info de WebSocket
        ws_count = manager.get_connection_count()
        logger.info(f"📡 WebSocket broadcast: {ws_count} clients conectados")

        return {
            "status": "received",
            "event": event_type,
            "session": session_name,
            "handler_result": result,
            "websocket_clients": ws_count,
            "timestamp": datetime.now().isoformat(),
        }

    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid JSON")

    except HTTPException:
        raise

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Webhook processing error")


@router.get(
    "/get-messages",
    summary="Compat: lista eventos recentes do cache (debug)",
    description="Mantido para testes e clientes legados; dados vêm do deque interno de eventos.",
)
async def legacy_get_messages(limit: int = 100):
    events = list(webhook_events_cache)
    events.sort(key=lambda e: e.get("timestamp", 0), reverse=True)
    chunk = events[:limit]
    return {"status": "ok", "count": len(chunk), "messages": chunk}


@router.post(
    "/simulate-message",
    summary="Compat: simula mensagem e incrementa cache de debug",
)
async def legacy_simulate_message():
    test_id = f"test_{uuid.uuid4().hex[:12]}"
    webhook_events_cache.append(
        {
            "id": test_id,
            "timestamp": int(datetime.now().timestamp() * 1000),
            "event": "message",
            "session": "default",
            "payload": {
                "id": test_id,
                "body": "Mensagem simulada para testes",
                "fromMe": False,
                "hasMedia": False,
                "type": "chat",
            },
        }
    )
    return {
        "status": "ok",
        "test_message_id": test_id,
        "cache_size": len(webhook_events_cache),
    }


@router.get("/webhook-events")
async def get_webhook_events(limit: int = 10):
    """Get recent webhook events (debug only)."""
    events = list(webhook_events_cache)
    events.sort(key=lambda e: e.get("timestamp", 0), reverse=True)
    return {
        "status": "ok",
        "count": len(events[:limit]),
        "total": len(webhook_events_cache),
        "events": events[:limit],
    }


@router.get("/ws-status")
async def websocket_status():
    """WebSocket connection status."""
    return {
        "status": "ok",
        "active_connections": manager.get_connection_count(),
        "stats": manager.get_stats(),
    }


@router.get("/redis-status", summary="Diagnóstico Redis/Upstash")
async def redis_status():
    """
    Diagnóstico completo do Redis/Upstash:
    - Conexão ativa?
    - URL configurada
    - Stats de operações
    - Contatos em cache
    """
    from src.config import settings

    # Determinar qual sistema está em uso
    using_upstash = bool(settings.UPSTASH_REDIS_REST_URL and settings.UPSTASH_REDIS_REST_TOKEN)

    result = {
        "provider": "Upstash" if using_upstash else "Redis (local)",
        "upstash_url": settings.UPSTASH_REDIS_REST_URL if using_upstash else None,
        "redis_url": settings.REDIS_MESSAGES_URL if not using_upstash else None,
        "cache_instance": message_cache is not None,
        "connected": False,
        "error": None,
        "stats": None,
    }

    if not message_cache:
        result["error"] = "MessageHistoryCache not initialized"
        return result

    if not message_cache._initialized:
        result["error"] = "Cache provider (Redis/Upstash) not initialized"
        return result

    try:
        stats = await message_cache.get_stats()
        result["connected"] = "error" not in stats
        result["stats"] = stats
    except Exception as e:
        result["error"] = str(e)

    return result


@router.get("/redis-history/{chat_id}", summary="Ver histórico Redis de um chat")
async def redis_chat_history(chat_id: str, company_id: str = "default", limit: int = 10):
    """
    Busca histórico de mensagens de um chat específico no Redis.
    Útil para debug: ver se mensagens estão sendo salvas em tempo real.
    """
    if not message_cache:
        return {"error": "MessageHistoryCache not initialized"}

    try:
        messages = await message_cache.get_history(
            company_id=company_id, chat_id=chat_id, limit=limit
        )
        count = await message_cache.get_message_count(company_id=company_id, chat_id=chat_id)
        return {
            "chat_id": chat_id,
            "company_id": company_id,
            "total_in_cache": count,
            "messages_returned": len(messages) if messages else 0,
            "messages": messages,
            "cache_hit": messages is not None,
        }
    except Exception as e:
        return {"error": str(e), "chat_id": chat_id}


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
            "hasMedia": False,
        },
    }

    try:
        await manager.broadcast_json(test_event)
        return {
            "status": "success",
            "message": "Test event sent to WebSocket clients",
            "connections": manager.get_connection_count(),
        }
    except Exception as e:
        logger.error(f"Test WebSocket error: {e}")
        return {"status": "error", "message": str(e)}
