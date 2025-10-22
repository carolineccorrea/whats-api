import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock
from src.main import app

@pytest.mark.asyncio
async def test_get_chat_messages_with_cache(monkeypatch):
    # Mock do serviço de mensagens
    mock_messages = [
        {"id": "msg1", "body": "Olá!", "fromMe": False},
        {"id": "msg2", "body": "Oi!", "fromMe": True}
    ]
    
    # Mock do cache_service
    class DummyCache:
        def __init__(self):
            self._store = {}
        async def get(self, key):
            return self._store.get(key)
        async def set(self, key, value, ttl):
            self._store[key] = value
    
    dummy_cache = DummyCache()
    
    # Força o cache vazio na primeira chamada
    monkeypatch.setattr("src.presentation.controllers.chat_controller.get_cache_service", lambda: dummy_cache)
    monkeypatch.setattr("src.presentation.controllers.chat_controller.whatsapp_service.get_messages", AsyncMock(return_value=mock_messages))

    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Primeira chamada: cache MISS
        resp1 = await ac.get("/api/default/messages/5511999999999?limit=2&cache_enabled=true")
        assert resp1.status_code == 200
        data1 = resp1.json()
        assert data1["success"] is True
        assert data1["messages"] == mock_messages

        # Segunda chamada: cache HIT
        resp2 = await ac.get("/api/default/messages/5511999999999?limit=2&cache_enabled=true")
        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["success"] is True
        assert data2["messages"] == mock_messages

        # Terceira chamada: cache desativado
        resp3 = await ac.get("/api/default/messages/5511999999999?limit=2&cache_enabled=false")
        assert resp3.status_code == 200
        data3 = resp3.json()
        assert data3["success"] is True
        assert data3["messages"] == mock_messages
