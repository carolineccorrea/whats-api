import pytest
from httpx import AsyncClient
from src.main import app

@pytest.mark.asyncio
async def test_webhook_message(monkeypatch):
    # Mock do método send_text para não enviar mensagem real
    async def fake_send_text(session, chat_id, body):
        print(f"[TESTE] send_text chamado: session={session}, chat_id={chat_id}, body={body}")
        return {"status": "ok"}

    # Pega o handler real
    from src.presentation.controllers.webhook_controller import webhook_handler
    monkeypatch.setattr(webhook_handler.message_service, "send_text", fake_send_text)

    payload = {
        "event": "message",
        "session": "default",
        "payload": {
            "id": "msg_001",
            "chatId": "5524998808299@c.us",
            "from": "5521990760676@c.us",
            "body": "🎉 FUNCIONOU! Teste de WebSocket!",
            "timestamp": 1697500000,
            "fromMe": True
        }
    }

    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/webhook", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
