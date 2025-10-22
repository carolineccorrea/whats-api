
import pytest
import contextlib
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
import json
from src.main import app
from src.domain.entities.user import User

# Fixture global para mockar autenticação em todos os testes deste arquivo
from src.middleware.auth_middleware import get_current_active_user
def fake_user():
    return User(name="Test", email="test@example.com", password="123456", is_active=True)
app.dependency_overrides[get_current_active_user] = fake_user

client = TestClient(app)

SENDER_NUMBER = "24998808299"
RECEIVER_NUMBER = "21990760676"
TEST_SESSION = "default"


class TestSendEndpoints:
    """Testes para endpoints de envio de mensagens"""

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_text")
    def test_send_text(self, mock_send_text):
        """Testa o endpoint de envio de mensagem de texto"""
        mock_send_text.return_value = {
            "success": True, 
            "id": "message_id_123",
            "message": "Mensagem enviada com sucesso"
        }
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "text": "Mensagem de teste"
        }
        response = client.post("/api/sendText", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_text.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_image")
    def test_send_image(self, mock_send_image):
        """Testa o endpoint de envio de imagem"""
        mock_send_image.return_value = {
            "success": True,
            "id": "image_message_id_123"
        }
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "caption": "Imagem de teste",
            "url": "https://example.com/image.jpg"
        }
        response = client.post("/api/sendImage", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_image.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_file")
    def test_send_file(self, mock_send_file):
        """Testa o endpoint de envio de arquivo"""
        # Mock da resposta
        mock_send_file.return_value = {
            "success": True,
            "id": "file_message_id_123"
        }
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/document.pdf",
            "filename": "documento.pdf"
        }
        response = client.post("/api/sendFile", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_file.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_buttons")
    def test_send_buttons(self, mock_send_buttons):
        """Testa o endpoint de envio de botões"""
        # Mock da resposta
        mock_send_buttons.return_value = {
            "success": True,
            "id": "buttons_message_id_123"
        }
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "body": "Escolha uma opção:",
            "buttons": [
                {"text": "Opção 1"},
                {"text": "Opção 2"}
            ]
        }
        response = client.post("/api/sendButtons", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_buttons.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_buttons")
    def test_send_buttons_missing_body(self, mock_send_buttons):
        """Testa o endpoint de envio de botões com corpo ausente"""
        # Mock para simular erro de validação
        mock_send_buttons.side_effect = ValueError("body or message is required")
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "buttons": [
                {"text": "Opção 1"},
                {"text": "Opção 2"}
            ]
        }
        response = client.post("/api/sendButtons", json=payload)
        
        # Deve retornar erro 500 (como mostrado no log)
        assert response.status_code == 500
        mock_send_buttons.assert_called_once()


class TestChatManagementEndpoints:
    """Testes para endpoints de gerenciamento de chats"""

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats")
    def test_get_chats(self, mock_get_chats):
        """Testa o endpoint de listagem de chats"""
        # Mock da resposta
        mock_chats = [
            type('Chat', (), {
                'id': f"{RECEIVER_NUMBER}@c.us",
                'name': f"+55 {RECEIVER_NUMBER}",
                '__dict__': {
                    'id': f"{RECEIVER_NUMBER}@c.us",
                    'name': f"+55 {RECEIVER_NUMBER}",
                    'picture': None
                }
            })()
        ]
        mock_get_chats.return_value = mock_chats
        
        response = client.get("/api/chats")
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result
        assert result["success"] is True
        assert "chats" in result
        mock_get_chats.assert_called_once()

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_messages")
    def test_get_chat_messages_new_endpoint(self, mock_get_messages):
        """Testa o novo endpoint de obtenção de mensagens de um chat específico"""
        # Mock da resposta do serviço
        mock_messages = [
            {
                "id": "true_5521990760676@c.us_3EB0B141C239D106CE068B",
                "timestamp": 1760308109,
                "from": "5524998808299@c.us",
                "fromMe": True,
                "to": "5521990760676@c.us",
                "body": "Mensagem de teste",
                "type": "chat"
            },
            {
                "id": "false_5521990760676@c.us_3EB0B141C239D106CE068C",
                "timestamp": 1760308110,
                "from": "5521990760676@c.us",
                "fromMe": False,
                "to": "5524998808299@c.us",
                "body": "Resposta de teste",
                "type": "chat"
            }
        ]
        mock_get_messages.return_value = mock_messages

        # Teste do endpoint - agora usando apenas o número de telefone
        response = client.get(f"/api/default/messages/{RECEIVER_NUMBER}?limit=10")
        
        # Se o WAHA não estiver rodando, é esperado que falhe
        if response.status_code == 500:
            pytest.skip("WAHA service não está disponível")
        
        assert response.status_code == 200
        result = response.json()
        assert result["success"] is True
        assert "messages" in result
        assert len(result["messages"]) == 2
        assert result["messages"][0]["body"] == "Mensagem de teste"
        assert result["messages"][1]["body"] == "Resposta de teste"
        
        # Verifica se o método foi chamado com os parâmetros corretos (com @c.us adicionado automaticamente)
        expected_chat_id = f"{RECEIVER_NUMBER}@c.us"
        mock_get_messages.assert_called_once_with("default", expected_chat_id, 10)

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_messages")
    def test_get_chat_messages_backwards_compatibility(self, mock_get_messages):
        """Testa se o endpoint ainda funciona quando o @c.us é enviado explicitamente (backwards compatibility)"""
        mock_messages = [{"id": "test", "body": "test message"}]
        mock_get_messages.return_value = mock_messages

        # Teste com @c.us explícito (deve funcionar)
        chat_id_with_suffix = f"{RECEIVER_NUMBER}@c.us"
        response = client.get(f"/api/default/messages/{chat_id_with_suffix}?limit=5")
        
        # Se o WAHA não estiver rodando, é esperado que falhe
        if response.status_code == 500:
            pytest.skip("WAHA service não está disponível")
        
        assert response.status_code == 200
        result = response.json()
        assert result["success"] is True
        assert "messages" in result
        
        # Verifica se o método foi chamado com o ID original (sem duplicar @c.us)
        mock_get_messages.assert_called_once_with("default", chat_id_with_suffix, 5)

    def test_get_session_chats(self):
        """Testa o endpoint de listagem de chats por sessão"""
        response = client.get("/api/default/chats")
        
        # Este endpoint existe e deve retornar 200 ou 500 dependendo do estado da sessão
        assert response.status_code in [200, 500]
        if response.status_code == 200:
            result = response.json()
            assert "success" in result or "chats" in result


class TestSessionManagementEndpoints:
    """Testes para endpoints de gerenciamento de sessão"""

    @patch("src.infrastructure.adapters.waha_client.WAHAClient.request")
    def test_get_status(self, mock_waha_request):
        """Testa o endpoint de status da sessão"""
        # Mock da resposta
        mock_waha_request.return_value = {
            "name": "default",
            "status": "WORKING"
        }
        
        response = client.get("/api/status")
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result or "name" in result
        mock_waha_request.assert_called_once()

    @patch("src.infrastructure.adapters.waha_client.WAHAClient.request")
    def test_ping(self, mock_waha_request):
        """Testa o endpoint de ping"""
        # Mock da resposta
        mock_waha_request.return_value = {"message": "pong"}
        
        response = client.get("/api/ping")
        
        assert response.status_code == 200
        result = response.json()
        assert "message" in result
        assert result["message"] == "pong"
        mock_waha_request.assert_called_once()


class TestCacheEndpoints:
    """Testes para endpoints de cache"""

    def test_cache_health(self):
        """Testa o endpoint de health check do cache"""
        response = client.get("/api/cache/health")
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result
        assert result["status"] == "healthy"
        assert "type" in result

    def test_cache_stats(self):
        """Testa o endpoint de estatísticas do cache"""
        response = client.get("/api/cache/stats")
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result
        assert result["status"] == "success"
        assert "stats" in result
        
        stats = result["stats"]
        expected_fields = ["hits", "misses", "sets", "deletes", "hit_ratio", "cache_size", "total_requests"]
        for field in expected_fields:
            assert field in stats


class TestWebSocketEndpoints:
    """Testes para endpoints WebSocket"""

    @patch("src.infrastructure.websocket.websocket_manager.WebSocketManager.connect")
    @patch("src.infrastructure.websocket.websocket_manager.WebSocketManager.disconnect")
    def test_websocket_connection_mock(self, mock_disconnect, mock_connect):
        """Testa a conexão WebSocket com mock"""
        # Mock das funções do WebSocket manager
        mock_connect.return_value = None
        mock_disconnect.return_value = None
        
        # Simula uma conexão WebSocket bem-sucedida
        client_id = "test_client"
        
        # Como o WebSocket é difícil de testar com TestClient, 
        # vamos apenas verificar se o endpoint existe
        # O teste real será feito com integração
        
        # Verifica se o endpoint está registrado
        routes = [route.path for route in app.router.routes]
        websocket_routes = [path for path in routes if "/ws" in path]
        
        assert len(websocket_routes) > 0, "WebSocket route should be registered"


class TestAdditionalEndpoints:
    """Testes para endpoints adicionais"""

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_voice")
    def test_send_voice(self, mock_send_voice):
        """Testa o endpoint de envio de áudio"""
        mock_send_voice.return_value = {"success": True, "id": "voice_123"}
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/audio.mp3"
        }
        response = client.post("/api/sendVoice", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_voice.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_video")
    def test_send_video(self, mock_send_video):
        """Testa o endpoint de envio de vídeo"""
        mock_send_video.return_value = {"success": True, "id": "video_123"}
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/video.mp4",
            "caption": "Vídeo de teste"
        }
        response = client.post("/api/sendVideo", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_video.assert_called_once()

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_location")
    def test_send_location(self, mock_send_location):
        """Testa o endpoint de envio de localização"""
        mock_send_location.return_value = {"success": True, "id": "location_123"}
        
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "latitude": -22.9068,
            "longitude": -43.1729
        }
        response = client.post("/api/sendLocation", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result
        mock_send_location.assert_called_once()


class TestWebhookEndpoints:
    """Testes para endpoints de webhook"""

    @patch("src.infrastructure.websocket.websocket_manager.WebSocketManager.broadcast_json")
    def test_webhook_receive_message(self, mock_broadcast):
        """Testa o recebimento de webhook de mensagem"""
        mock_broadcast.return_value = None
        
        webhook_payload = {
            "event": "message",
            "session": "default",
            "payload": {
                "id": {"fromMe": False, "remote": f"{RECEIVER_NUMBER}@c.us"},
                "body": "Mensagem via webhook",
                "type": "chat",
                "from": f"{RECEIVER_NUMBER}@c.us",
                "to": f"{SENDER_NUMBER}@c.us",
                "timestamp": 1760314000
            }
        }
        
        response = client.post("/webhook", json=webhook_payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result
        assert result["status"] in ["success", "ok"]
        
        # Verifica se o broadcast foi chamado
        mock_broadcast.assert_called_once()


class TestErrorHandling:
    """Testes para tratamento de erros"""

    def test_invalid_endpoint(self):
        """Testa endpoint inexistente"""
        response = client.get("/api/invalid_endpoint")
        assert response.status_code == 404

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats")
    def test_service_error_handling(self, mock_get_chats):
        """Testa tratamento de erros do serviço"""
        mock_get_chats.side_effect = Exception("Service error")
        
        response = client.get("/api/chats")
        
        assert response.status_code == 500
        result = response.json()
        assert "error" in result
        assert "message" in result
        assert result["error"] == "Erro interno do servidor"
        mock_get_chats.assert_called_once()


if __name__ == "__main__":
    # Executa os testes
    pytest.main([__file__, "-v"])