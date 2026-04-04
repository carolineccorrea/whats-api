import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.infrastructure.websocket.websocket_manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["\ud83d\udcf1 WebSocket Tempo Real"])


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Mantém conexão WebSocket para receber eventos em tempo real."""
    await manager.connect(websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as exc:
        logger.error(f"WebSocket error: {exc}")
        manager.disconnect(websocket)
