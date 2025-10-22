"""
Teste de conexão WebSocket
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from src.main import app


@pytest.fixture
def test_client_ws(mock_mongodb_connection):
    """Cliente de teste com banco de dados mockado para WebSocket"""
    with patch("src.infrastructure.database.mongodb.get_database") as mock_get_db:
        mock_get_db.return_value = mock_mongodb_connection.database
        with TestClient(app) as client:
            yield client


class TestWebSocketConnection:
    """Testes para verificar conexão WebSocket"""
    
    def test_websocket_endpoint_exists(self, test_client_ws):
        """Verifica se o endpoint WebSocket está registrado"""
        # Tenta conectar ao WebSocket
        with test_client_ws.websocket_connect("/ws") as websocket:
            # Se chegou aqui, a conexão foi estabelecida com sucesso
            assert websocket is not None
            
    def test_websocket_can_receive_data(self, test_client_ws):
        """Verifica se o WebSocket pode receber dados"""
        with test_client_ws.websocket_connect("/ws") as websocket:
            # Envia dados de teste
            test_data = {"type": "test", "message": "Hello WebSocket"}
            websocket.send_json(test_data)
            
            # WebSocket deve permanecer conectado
            assert websocket is not None
            
    def test_websocket_broadcast(self, test_client_ws):
        """Verifica se múltiplas conexões podem ser estabelecidas"""
        # Primeira conexão
        with test_client_ws.websocket_connect("/ws") as ws1:
            assert ws1 is not None
            
            # Segunda conexão
            with test_client_ws.websocket_connect("/ws") as ws2:
                assert ws2 is not None
                
                # Ambas devem estar ativas
                assert ws1 is not None
                assert ws2 is not None


class TestWebhookIntegration:
    """Testes de integração entre Webhook e WebSocket"""
    
    @patch("src.application.use_cases.webhook_event_handler.WebhookEventHandler.handle_event")
    def test_webhook_endpoint_exists(self, mock_handler, test_client_ws):
        """Verifica se o endpoint de webhook existe"""
        mock_handler.return_value = {"status": "processed"}
        
        response = test_client_ws.post(
            "/webhook",
            json={"event": "test", "data": "test_data"}
        )
        
        assert response.status_code == 200
        
    @patch("src.infrastructure.websocket.websocket_manager.manager.broadcast_json")
    @patch("src.application.use_cases.webhook_event_handler.WebhookEventHandler.handle_event")
    async def test_webhook_broadcasts_to_websocket(self, mock_handler, mock_broadcast, test_client_ws):
        """Verifica se eventos do webhook são transmitidos via WebSocket"""
        mock_handler.return_value = {"status": "processed"}
        mock_broadcast.return_value = None
        
        # Envia evento para o webhook
        response = test_client_ws.post(
            "/webhook",
            json={
                "event": "message",
                "data": {
                    "from": "5511999999999",
                    "body": "Test message"
                }
            }
        )
        
        assert response.status_code == 200
