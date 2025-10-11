import pytest
from unittest.mock import AsyncMock, patch
from fastapi import WebSocket

from src.websocket import ConnectionManager

@pytest.mark.asyncio
async def test_connection_manager_connect():
    """Testa se o ConnectionManager adiciona uma conexão WebSocket."""
    manager = ConnectionManager()
    mock_websocket = AsyncMock(spec=WebSocket)
    client_id = "test_client"

    await manager.connect(mock_websocket, client_id)

    assert client_id in manager.active_connections
    assert manager.active_connections[client_id] == mock_websocket
    mock_websocket.accept.assert_called_once()

def test_connection_manager_disconnect():
    """Testa se o ConnectionManager remove uma conexão WebSocket."""
    manager = ConnectionManager()
    client_id = "test_client"
    # Adicionar manualmente para testar a desconexão
    manager.active_connections[client_id] = AsyncMock(spec=WebSocket)

    assert client_id in manager.active_connections
    manager.disconnect(client_id)
    assert client_id not in manager.active_connections

@pytest.mark.asyncio
async def test_connection_manager_broadcast_json():
    """Testa se o ConnectionManager envia uma mensagem JSON para todas as conexões."""
    manager = ConnectionManager()
    mock_ws1 = AsyncMock(spec=WebSocket)
    mock_ws2 = AsyncMock(spec=WebSocket)
    
    manager.active_connections["client1"] = mock_ws1
    manager.active_connections["client2"] = mock_ws2

    test_message = {"event": "message", "data": "hello"}
    await manager.broadcast_json(test_message)

    mock_ws1.send_json.assert_called_once_with(test_message)
    mock_ws2.send_json.assert_called_once_with(test_message)
