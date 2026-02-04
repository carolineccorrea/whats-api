import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from src.infrastructure.websocket.websocket_manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["\ud83d\udcf1 WebSocket Tempo Real"])

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, client_id: str = "anonymous"):
    """Mantem conexao WebSocket para enviar eventos em tempo real.

    Parametros:
    - client_id: identificador opcional passado via query string, usado apenas para logs.
    """
    logger.info(f"WebSocket connect: client_id={client_id}")
    await manager.connect(websocket)

    try:
        while True:
            # Mantem a conexao ativa e captura mensagens de ping do cliente
            await websocket.receive_text()
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnect: client_id={client_id}")
        await manager.disconnect(websocket)
    except Exception as exc:  # Em caso de erro inesperado, encerra a conexao de forma controlada
        logger.error(f"WebSocket error for client_id={client_id}: {exc}")
        await manager.disconnect(websocket)
