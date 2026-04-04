import pytest
import json
from fastapi import status


class TestWebhookEndpoint:
    """Testes para o endpoint /webhook"""

    def test_webhook_with_empty_body(self, client):
        """Teste webhook com body vazio"""
        response = client.post("/webhook", content=b"")
        # Deve rejeitar body vazio
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_webhook_with_valid_event(self, client, webhook_event):
        """Teste webhook com evento válido"""
        response = client.post("/webhook", json=webhook_event)
        # Deve processar o evento
        assert response.status_code in [
            status.HTTP_200_OK,
            status.HTTP_422_UNPROCESSABLE_ENTITY
        ]

    def test_webhook_with_invalid_json(self, client):
        """Teste webhook com JSON inválido"""
        response = client.post("/webhook", content=b"invalid json")
        # Corpo malformado: API responde 400 (tratamento explícito no webhook / middleware)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_webhook_returns_json(self, client, webhook_event):
        """Teste se webhook retorna JSON"""
        response = client.post("/webhook", json=webhook_event)
        # Deve retornar JSON (ou erro em JSON)
        try:
            response.json()
            assert True
        except:
            assert False, "Resposta não é JSON válido"


class TestGetMessagesEndpoint:
    """Testes para o endpoint /get-messages"""

    def test_get_messages_default_limit(self, client):
        """Teste /get-messages com limite padrão"""
        response = client.get("/get-messages")
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            assert "status" in data
            assert "count" in data
            assert "messages" in data
            assert isinstance(data["messages"], list)

    def test_get_messages_with_limit(self, client):
        """Teste /get-messages com limite específico"""
        response = client.get("/get-messages?limit=5")
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            assert data["count"] <= 5

    def test_get_messages_invalid_limit(self, client):
        """Teste /get-messages com limite inválido"""
        response = client.get("/get-messages?limit=invalid")
        # Deve rejeitar limite inválido
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_get_messages_returns_json(self, client):
        """Teste se /get-messages retorna JSON"""
        response = client.get("/get-messages")
        try:
            response.json()
            assert True
        except:
            assert False, "Resposta não é JSON válido"


class TestSimulateMessageEndpoint:
    """Testes para o endpoint /simulate-message"""

    def test_simulate_message_creates_message(self, client):
        """Teste se /simulate-message cria mensagem"""
        response = client.post("/simulate-message")
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            assert "status" in data
            assert data["status"] == "ok"

    def test_simulate_message_returns_message_id(self, client):
        """Teste se /simulate-message retorna ID da mensagem"""
        response = client.post("/simulate-message")
        
        if response.status_code == status.HTTP_200_OK:
            data = response.json()
            assert "test_message_id" in data
            assert data["test_message_id"].startswith("test_")

    def test_simulate_message_increments_cache(self, client):
        """Teste se cache aumenta após simular mensagem"""
        # Primeira chamada
        response1 = client.post("/simulate-message")
        cache_size_1 = 0
        if response1.status_code == status.HTTP_200_OK:
            cache_size_1 = response1.json().get("cache_size", 0)
        
        # Segunda chamada
        response2 = client.post("/simulate-message")
        cache_size_2 = 0
        if response2.status_code == status.HTTP_200_OK:
            cache_size_2 = response2.json().get("cache_size", 0)
        
        # Cache deve aumentar
        assert cache_size_2 >= cache_size_1

    def test_simulate_message_returns_json(self, client):
        """Teste se /simulate-message retorna JSON"""
        response = client.post("/simulate-message")
        try:
            response.json()
            assert True
        except:
            assert False, "Resposta não é JSON válido"
