"""
Testes adicionais para endpoints específicos da API
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from src.main import app
from src.domain.entities.user import User
import contextlib

class DummyUser(User):
    def __init__(self):
        super().__init__(name="Test", email="test@example.com", password="123456", is_active=True)

@contextlib.contextmanager
def mock_auth():
    # Patch get_current_active_user para sempre retornar DummyUser
    from fastapi import Depends
    from src.presentation.controllers import chat_controller
    chat_controller.get_current_active_user = lambda: DummyUser()
    yield

client = TestClient(app)

class TestNewAPIEndpoints:
    """Testes para novos endpoints implementados"""

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_smart_ordering(self, mock_get_chats):
        """Testa endpoint de chats com ordenação inteligente"""
        with mock_auth():
            mock_get_chats.return_value = [
                {
                    "id": "chat1@c.us",
                    "name": "Chat Importante", 
                    "pinned": True,
                    "unreadCount": 5,
                    "timestamp": 1000
                },
                {
                    "id": "chat2@c.us",
                    "name": "Chat Normal",
                    "pinned": False, 
                    "unreadCount": 0,
                    "timestamp": 2000
                }
            ]
            response = client.get("/api/default/chats?sort_by=smart&order=desc")
            assert response.status_code == 200
            result = response.json()
            assert result["status"] == "success"
            assert "data" in result
            assert result["sort_by"] == "smart"
            assert result["order"] == "desc"
            mock_get_chats.assert_called_once_with("default", "smart", "desc")

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_timestamp_ordering(self, mock_get_chats):
        """Testa ordenação por timestamp"""
        with mock_auth():
            mock_get_chats.return_value = []
            response = client.get("/api/default/chats?sort_by=timestamp&order=asc")
            assert response.status_code == 200
            result = response.json()
            assert result["sort_by"] == "timestamp"
            assert result["order"] == "asc"

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_unread_ordering(self, mock_get_chats):
        """Testa ordenação por mensagens não lidas"""
        with mock_auth():
            mock_get_chats.return_value = []
            response = client.get("/api/default/chats?sort_by=unread")
        
            assert response.status_code == 200
            result = response.json()
            assert result["sort_by"] == "unread"
        assert result["order"] == "desc"  # Padrão

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_name_ordering(self, mock_get_chats):
        """Testa ordenação alfabética por nome"""
        mock_get_chats.return_value = []
        
        response = client.get("/api/default/chats?sort_by=name&order=asc")
        
        assert response.status_code == 200
        result = response.json()
        assert result["sort_by"] == "name"
        assert result["order"] == "asc"

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_pinned_ordering(self, mock_get_chats):
        """Testa ordenação por chats fixados"""
        mock_get_chats.return_value = []
        
        response = client.get("/api/default/chats?sort_by=pinned")
        
        assert response.status_code == 200
        result = response.json()
        assert result["sort_by"] == "pinned"

    def test_health_endpoint(self):
        """Testa endpoint de health check"""
        response = client.get("/health")
        
        assert response.status_code == 200
        result = response.json()
        assert result == {"status": "healthy"}

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_text")
    def test_send_text_success(self, mock_send):
        """Testa envio de mensagem de texto com sucesso"""
        mock_send.return_value = {"success": True, "id": "msg123"}
        
        payload = {
            "chatId": "5521999999999@c.us",
            "text": "Teste de mensagem"
        }
        
        response = client.post("/api/sendText", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "success" in result or "id" in result

    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.send_text")
    def test_send_text_error(self, mock_send):
        """Testa erro no envio de mensagem"""
        mock_send.side_effect = Exception("Erro no envio")
        
        payload = {
            "chatId": "invalid",
            "text": "Teste"
        }
        
        response = client.post("/api/sendText", json=payload)
        
        assert response.status_code == 500


class TestCacheEndpoints:
    """Testes para endpoints de cache"""
    
    def test_cache_health_endpoint(self):
        """Testa endpoint de saúde do cache"""
        response = client.get("/api/cache/health")
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result
        assert result["status"] in ["healthy", "Cache is operational"]

    def test_cache_stats_endpoint(self):
        """Testa endpoint de estatísticas do cache"""
        response = client.get("/api/cache/stats")
        
        assert response.status_code == 200
        result = response.json()
        assert "stats" in result
        assert "hits" in result["stats"] or "cache_size" in result["stats"]


class TestSessionEndpoints:
    """Testes para endpoints de sessão"""

    @patch("src.infrastructure.adapters.waha_session_service.WAHASessionService.get_sessions")
    def test_list_sessions(self, mock_sessions):
        """Testa listagem de sessões"""
        mock_sessions.return_value = [{"name": "default", "status": "WORKING"}]
        
        response = client.get("/api/sessions")
        
        assert response.status_code == 200
        mock_sessions.assert_called_once()

    @patch("src.infrastructure.adapters.waha_session_service.WAHASessionService.get_status")
    def test_session_status(self, mock_status):
        """Testa obtenção de status da sessão"""
        mock_status.return_value = {"status": "WORKING"}
        
        response = client.get("/api/status")
        
        assert response.status_code == 200
        mock_status.assert_called_once()


class TestMessageEndpoints:
    """Testes para endpoints de mensagens"""

    @pytest.mark.skip(reason="Método get_messages não implementado no WAHAMessageService")
    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.get_messages")
    def test_get_messages_new_format(self, mock_get_messages):
        """Testa novo formato de endpoint de mensagens"""
        mock_get_messages.return_value = [
            {"id": "msg1", "body": "Teste", "fromMe": False}
        ]
        
        response = client.get("/api/default/messages/5521999999999")
        
        assert response.status_code == 200
        result = response.json()
        assert "messages" in result
        mock_get_messages.assert_called_once()

    @pytest.mark.skip(reason="Método get_messages não implementado no WAHAMessageService")
    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.get_messages")
    def test_get_messages_with_limit(self, mock_get_messages):
        """Testa endpoint de mensagens com limite"""
        mock_get_messages.return_value = []
        
        response = client.get("/api/default/messages/5521999999999?limit=50")
        
        assert response.status_code == 200
        mock_get_messages.assert_called_once()

    @pytest.mark.skip(reason="Método get_messages não implementado no WAHAMessageService")
    @patch("src.infrastructure.adapters.waha_message_service.WAHAMessageService.get_messages")
    def test_get_messages_backwards_compatibility(self, mock_get_messages):
        """Testa compatibilidade com formato antigo"""
        mock_get_messages.return_value = []
        
        response = client.get("/api/default/messages/5521999999999@c.us")
        
        assert response.status_code == 200
        mock_get_messages.assert_called_once()


class TestNewAPIEndpoints:
    """Testes para novos endpoints implementados"""

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_smart_ordering(self, mock_get_chats):
        with mock_auth():
            mock_get_chats.return_value = [
                {
                    "id": "chat1@c.us",
                    "name": "Chat Importante", 
                    "pinned": True,
                    "unreadCount": 5,
                    "timestamp": 1000
                },
                {
                    "id": "chat2@c.us",
                    "name": "Chat Normal",
                    "pinned": False, 
                    "unreadCount": 0,
                    "timestamp": 2000
                }
            ]
            response = client.get("/api/default/chats?sort_by=smart&order=desc")
            assert response.status_code == 200
            result = response.json()
            assert result["status"] == "success"
            assert "data" in result
            assert result["sort_by"] == "smart"
            assert result["order"] == "desc"
            mock_get_chats.assert_called_once_with("default", "smart", "desc")

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_timestamp_ordering(self, mock_get_chats):
        with mock_auth():
            mock_get_chats.return_value = []
            response = client.get("/api/default/chats?sort_by=timestamp&order=asc")
            assert response.status_code == 200
            result = response.json()
            assert result["sort_by"] == "timestamp"
            assert result["order"] == "asc"

    @patch("src.infrastructure.adapters.waha_service.WAHAService.get_chats_detailed")
    def test_get_chats_with_unread_ordering(self, mock_get_chats):
        with mock_auth():
            mock_get_chats.return_value = []
            response = client.get("/api/default/chats?sort_by=unread")
            assert response.status_code == 200
            result = response.json()
            assert result["sort_by"] == "unread"
            assert result["order"] == "desc"  # Padrão
        assert response.status_code == 200

    def test_concurrent_requests(self):
        """Testa requisições concorrentes"""
        import threading
        import time
        
        results = []
        
        def make_request():
            response = client.get("/health")
            results.append(response.status_code)
        
        # Faz várias requisições simultâneas
        threads = []
        for _ in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Aguarda todas terminarem
        for thread in threads:
            thread.join()
        
        # Todas devem ter sucesso
        assert all(status == 200 for status in results)
        assert len(results) == 10