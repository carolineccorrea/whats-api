import pytest
from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_websocket_endpoint():
    with client.websocket_connect("/api/ws?client_id=test_client") as websocket:
        assert websocket
        websocket.send_text("Hello World")


def test_websocket_broadcast():
    with client.websocket_connect("/api/ws") as websocket:
        assert websocket
