from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, HTTPException
from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.websocket.websocket_manager import manager
import logging
import json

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
        # Verificar se há conteúdo no body
        body = await request.body()
        if not body or body.strip() == b'':
            logger.warning("Webhook recebido com body vazio")
            raise HTTPException(
                status_code=400,
                detail="O corpo da requisição está vazio"
            )
        
        # Tentar fazer parse do JSON - vai lançar json.JSONDecodeError se inválido
        data = await request.json()
        return await webhook_handler.handle_event(data)
    
    except json.JSONDecodeError as e:
        # JSON inválido - será capturado pelo middleware global
        logger.warning(f"JSON inválido recebido no webhook: {str(e)}")
        raise
    
    except HTTPException:
        # Re-raise HTTPException para ser tratada normalmente
        raise
    
    except Exception as e:
        # Erro genérico
        logger.error(f"Erro ao processar webhook: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Erro ao processar webhook"
        )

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