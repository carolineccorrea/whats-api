import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from src.main import app

client = TestClient(app)

# Números de telefone para testes
SENDER_NUMBER = "24998808299"
RECEIVER_NUMBER = "21990760676"

# Configuração do mock para simular as respostas do WAHA
@pytest.fixture
def mock_proxy_request():
    with patch("src.main.proxy_request") as mock:
        mock.return_value = {"success": True, "message": "Mensagem enviada com sucesso"}
        yield mock

# Testes para os endpoints de envio de mensagens
class TestSendEndpoints:
    
    def test_send_text(self, mock_proxy_request):
        """Testa o endpoint de envio de mensagem de texto"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "text": "Mensagem de teste"
        }
        response = client.post("/api/sendText", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_image(self, mock_proxy_request):
        """Testa o endpoint de envio de imagem"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "caption": "Imagem de teste",
            "url": "https://example.com/image.jpg"
        }
        response = client.post("/api/sendImage", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_file(self, mock_proxy_request):
        """Testa o endpoint de envio de arquivo"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/document.pdf",
            "filename": "documento.pdf"
        }
        response = client.post("/api/sendFile", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_voice(self, mock_proxy_request):
        """Testa o endpoint de envio de mensagem de voz"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/audio.mp3"
        }
        response = client.post("/api/sendVoice", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_video(self, mock_proxy_request):
        """Testa o endpoint de envio de vídeo"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com/video.mp4",
            "caption": "Vídeo de teste"
        }
        response = client.post("/api/sendVideo", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_location(self, mock_proxy_request):
        """Testa o endpoint de envio de localização"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "latitude": -22.9068,
            "longitude": -43.1729,
            "title": "Rio de Janeiro"
        }
        response = client.post("/api/sendLocation", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_contact(self, mock_proxy_request):
        """Testa o endpoint de envio de contato"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "contactId": f"{SENDER_NUMBER}@c.us",
            "name": "Contato de Teste"
        }
        response = client.post("/api/sendContact", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_link(self, mock_proxy_request):
        """Testa o endpoint de envio de link"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "url": "https://example.com",
            "text": "Link de teste"
        }
        response = client.post("/api/sendLink", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_buttons(self, mock_proxy_request):
        """Testa o endpoint de envio de botões"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "body": "Escolha uma opção:",
            "buttons": [
                {"text": "Opção 1"},
                {"text": "Opção 2"},
                {"text": "Opção 3"}
            ]
        }
        response = client.post("/api/sendButtons", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_buttons_missing_body(self):
        """Testa o endpoint de envio de botões com corpo ausente"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "buttons": [
                {"text": "Opção 1"},
                {"text": "Opção 2"}
            ]
        }
        response = client.post("/api/sendButtons", json=payload)
        assert response.status_code == 400
        assert "error" in response.json()
        assert "body ou message é obrigatório" in response.json()["error"]
    
    def test_send_list(self, mock_proxy_request):
        """Testa o endpoint de envio de lista"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "title": "Lista de opções",
            "text": "Escolha uma opção da lista",
            "buttonText": "Ver opções",
            "sections": [
                {
                    "title": "Seção 1",
                    "rows": [
                        {"title": "Opção 1", "description": "Descrição da opção 1"},
                        {"title": "Opção 2", "description": "Descrição da opção 2"}
                    ]
                }
            ]
        }
        response = client.post("/api/sendList", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_send_poll(self, mock_proxy_request):
        """Testa o endpoint de envio de enquete"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "name": "Qual sua cor favorita?",
            "options": ["Azul", "Verde", "Vermelho", "Amarelo"],
            "multiselect": False
        }
        response = client.post("/api/sendPoll", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

# Testes para os endpoints de gestão de chats
class TestChatManagementEndpoints:

    def test_get_chats(self, mock_proxy_request):
        """Testa o endpoint de listagem de chats"""
        response = client.get("/api/chats")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

    def test_get_messages(self, mock_proxy_request):
        """Testa o endpoint de obtenção de mensagens de um chat"""
        response = client.get(f"/api/messages?chat_id={RECEIVER_NUMBER}@c.us")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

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

        # Teste do endpoint
        chat_id = f"{RECEIVER_NUMBER}@c.us"
        response = client.get(f"/api/default/messages/{chat_id}?limit=10")
        
        assert response.status_code == 200
        result = response.json()
        assert result["success"] is True
        assert "messages" in result
        assert len(result["messages"]) == 2
        assert result["messages"][0]["body"] == "Mensagem de teste"
        assert result["messages"][1]["body"] == "Resposta de teste"
        
        # Verifica se o método foi chamado com os parâmetros corretos
        mock_get_messages.assert_called_once_with("default", chat_id, 10)

    def test_check_number_status(self, mock_proxy_request):
        """Testa o endpoint de verificação de status de número"""
        response = client.get(f"/api/checkNumberStatus?phone={RECEIVER_NUMBER}")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

    def test_get_screenshot(self, mock_proxy_request):
        """Testa o endpoint de captura de tela"""
        response = client.get("/api/screenshot")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

    @patch("src.presentation.controllers.chat_controller.get_all_chat_pictures")
    def test_get_all_chat_pictures(self, mock_get_pictures_instance):
        """Testa o endpoint de obtenção de pictures de todos os chats"""
        # Mock da resposta do use case
        mock_get_pictures_instance.execute = AsyncMock(return_value=[
            {"chatId": "120363419869654736@g.us", "picture": "base64encodedimage"},
            {"chatId": "552199076076@c.us", "error": "No picture available"}
        ])

        response = client.get("/api/default/chats/pictures?concurrency=5")

        assert response.status_code == 200
        result = response.json()
        assert len(result) == 2
        assert result[0]["chatId"] == "120363419869654736@g.us"
        assert "picture" in result[0]
        assert result[1]["chatId"] == "552199076076@c.us"
        assert "error" in result[1]
        mock_get_pictures_instance.execute.assert_called_once_with("default", 5)

# Testes para os endpoints de gestão de sessão
class TestSessionManagementEndpoints:
    
    def test_get_status(self, mock_proxy_request):
        """Testa o endpoint de status da sessão"""
        response = client.get("/api/status")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_start_session(self, mock_proxy_request):
        """Testa o endpoint de início de sessão"""
        payload = {"restart": True}
        response = client.post("/api/start", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_stop_session(self, mock_proxy_request):
        """Testa o endpoint de parada de sessão"""
        response = client.post("/api/stop")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_ping(self, mock_proxy_request):
        """Testa o endpoint de ping"""
        mock_proxy_request.return_value = {"message": "pong"}
        response = client.get("/api/ping")
        assert response.status_code == 200
        assert "message" in response.json()
        assert response.json()["message"] == "pong"
    
    def test_create_session(self, mock_proxy_request):
        """Testa o endpoint de criação de sessão"""
        payload = {"name": "test_session"}
        response = client.post("/api/sessions", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_get_sessions(self, mock_proxy_request):
        """Testa o endpoint de listagem de sessões"""
        response = client.get("/api/sessions")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_start_specific_session(self, mock_proxy_request):
        """Testa o endpoint de início de sessão específica"""
        response = client.post("/api/sessions/default/start")
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

# Testes para os endpoints de interação com mensagens
class TestMessageInteractionEndpoints:
    
    def test_send_seen(self, mock_proxy_request):
        """Testa o endpoint de marcar mensagem como vista"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "messageId": "123456789"
        }
        response = client.post("/api/sendSeen", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_start_typing(self, mock_proxy_request):
        """Testa o endpoint de iniciar digitação"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us"
        }
        response = client.post("/api/startTyping", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_stop_typing(self, mock_proxy_request):
        """Testa o endpoint de parar digitação"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us"
        }
        response = client.post("/api/stopTyping", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_reaction(self, mock_proxy_request):
        """Testa o endpoint de reação a mensagem"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "messageId": "123456789",
            "reaction": "👍"
        }
        response = client.put("/api/reaction", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()
    
    def test_star_message(self, mock_proxy_request):
        """Testa o endpoint de favoritar mensagem"""
        payload = {
            "chatId": f"{RECEIVER_NUMBER}@c.us",
            "messageId": "123456789",
            "star": True
        }
        response = client.put("/api/star", json=payload)
        assert response.status_code == 200
        assert "success" in response.json()
        mock_proxy_request.assert_called_once()

# Testes para os endpoints legacy do broker
class TestLegacyEndpoints:
    
    def test_webhook(self, mock_proxy_request):
        """Testa o endpoint de webhook"""
        payload = {
            "chat": {"id": f"{RECEIVER_NUMBER}@c.us"},
            "from": f"{SENDER_NUMBER}@c.us",
            "message": {"text": "Olá"}
        }
        with patch("src.main.send_waha_message") as mock_send:
            mock_send.return_value = {"success": True}
            response = client.post("/webhook", json=payload)
            assert response.status_code == 200
            assert "status" in response.json()
    
    def test_send_message(self, mock_proxy_request):
        """Testa o endpoint de envio de mensagem manual"""
        with patch("src.main.send_waha_message") as mock_send:
            mock_send.return_value = {"success": True}
            response = client.post(f"/send-message?chat_id={RECEIVER_NUMBER}@c.us&message=Teste")
            assert response.status_code == 200
            assert "status" in response.json()
            assert response.json()["status"] == "sent"
    
    def test_get_sessions(self):
        """Testa o endpoint de obtenção de sessões ativas"""
        response = client.get("/sessions")
        assert response.status_code == 200
        assert "sessions" in response.json()
    
    def test_clear_session(self):
        """Testa o endpoint de limpeza de sessão"""
        response = client.delete(f"/sessions/{RECEIVER_NUMBER}@c.us")
        assert response.status_code == 200
        assert "status" in response.json()
        assert response.json()["status"] == "cleared"

class TestWebSocketEndpoints:
    client = TestClient(app)

    def test_websocket_connection(self):
        """Testa a conexão de um cliente ao endpoint WebSocket."""
        client_id = "dashboard"
        with self.client.websocket_connect(f"/ws/{client_id}") as websocket:
            # A conexão deve ser bem-sucedida
            assert websocket is not None
            # Opcional: testar o envio e recebimento de mensagens
            websocket.send_text("Olá do cliente")
            data = websocket.receive_text()
            assert data == "Mensagem recebida: Olá do cliente"

    @patch("src.main.manager.broadcast_json", new_callable=AsyncMock)
    def test_webhook_broadcasts_to_websocket(self, mock_broadcast):
        """Testa se o webhook transmite os eventos para os clientes WebSocket."""
        test_payload = {
            "event": "message",
            "chatId": "552199076076@c.us",
            "body": "Nova mensagem"
        }
        
        response = self.client.post("/webhook", json=test_payload)
        
        assert response.status_code == 200
        
        # Verificar se a função de broadcast foi chamada com o payload correto
        mock_broadcast.assert_called_once_with(test_payload)
