import pytest
from fastapi.testclient import TestClient
from src.main import app


@pytest.fixture
def client():
    """Fixture para cliente de teste"""
    return TestClient(app)


@pytest.fixture
def test_message():
    """Fixture para mensagem de teste"""
    return {
        "id": "test_123",
        "timestamp": 1234567890,
        "from": "5521999999999@c.us",
        "fromMe": False,
        "to": "5521990760676@c.us",
        "body": "Mensagem de teste",
        "hasMedia": False,
        "ack": 1,
        "type": "chat"
    }


@pytest.fixture
def webhook_event():
    """Fixture para evento webhook"""
    return {
        "id": "evt_123",
        "timestamp": 1234567890000,
        "event": "message",
        "session": "default",
        "me": {
            "id": "5521990760676@c.us",
            "pushName": "Carol"
        },
        "payload": {
            "id": "msg_123",
            "timestamp": 1234567890,
            "from": "5521999999999@c.us",
            "fromMe": False,
            "to": "5521990760676@c.us",
            "body": "Teste webhook",
            "hasMedia": False,
            "type": "chat"
        },
        "environment": {"tier": "CORE", "version": "2025.10.4"},
        "engine": "WEBJS"
    }
