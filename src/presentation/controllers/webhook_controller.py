from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.websocket.websocket_manager import manager
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["🔄 Webhook & WebSocket"])

message_service = WAHAMessageService()
webhook_handler = WebhookEventHandler(message_service, manager)

@router.post("/webhook",
    summary="🔔 Receber Eventos WAHA",
    description="""
    **Endpoint principal para receber eventos do WAHA** (WhatsApp HTTP API).
    
    ## 📨 **Eventos Suportados**
    - `message` - Nova mensagem recebida
    - `message.status` - Status de entrega/leitura  
    - `session.status` - Mudanças no status da sessão
    - `group.join` - Alguém entrou no grupo
    - `group.leave` - Alguém saiu do grupo
    
    ## 🔄 **Fluxo de Processamento**
    1. WAHA envia evento para este webhook
    2. Evento é processado e validado
    3. Automaticamente retransmitido via WebSocket 
    4. Clientes conectados recebem em tempo real
    
    ## 📡 **Configuração no WAHA**
    ```bash
    curl -X POST http://waha:3000/api/sessions/default/webhook \\
      -H "X-Api-Key: sua-chave" \\
      -d '{"url": "http://wpp-api:8000/webhook"}'
    ```
    
    ## ⚠️ **Segurança**
    - Configure webhook apenas em redes privadas
    - Use HTTPS em produção  
    - Valide origem dos requests
    """,
    response_description="Confirmação de processamento do evento")
async def receive_webhook(request: Request):
    """
    Webhook to receive events from WhatsApp via WAHA (e.g., new messages).
    Received events are broadcasted to all connected WebSocket clients.
    """
    try:
        data = await request.json()
        return await webhook_handler.handle_event(data)
    except ValueError as e:
        # JSON inválido - retornar erro amigável
        logger.warning(f"JSON inválido recebido no webhook: {str(e)}")
        return {"status": "error", "message": "JSON inválido", "detail": str(e)}
    except Exception as e:
        logger.error(f"Erro ao processar webhook: {str(e)}", exc_info=True)
        return {"status": "error", "message": "Erro ao processar webhook", "detail": str(e)}

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    try:
        await manager.connect(websocket)
        while True:
            try:
                data = await websocket.receive_json()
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