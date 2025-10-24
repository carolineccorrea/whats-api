import pytest
from datetime import datetime


class TestMessageValidation:
    """Testes para validação de mensagens"""

    def test_message_has_required_fields(self, test_message):
        """Teste se mensagem tem campos obrigatórios"""
        required_fields = ["id", "timestamp", "from", "body", "type"]
        
        for field in required_fields:
            assert field in test_message, f"Campo '{field}' faltando na mensagem"

    def test_message_timestamp_is_valid(self, test_message):
        """Teste se timestamp é válido"""
        assert isinstance(test_message["timestamp"], int)
        assert test_message["timestamp"] > 0

    def test_message_from_format(self, test_message):
        """Teste se 'from' está em formato correto"""
        assert "@c.us" in test_message["from"]

    def test_message_body_is_string(self, test_message):
        """Teste se body é string"""
        assert isinstance(test_message["body"], str)

    def test_message_type_is_valid(self, test_message):
        """Teste se type é válido"""
        valid_types = ["chat", "image", "video", "audio", "document"]
        assert test_message["type"] in valid_types


class TestWebhookEventValidation:
    """Testes para validação de eventos webhook"""

    def test_webhook_event_has_required_fields(self, webhook_event):
        """Teste se evento webhook tem campos obrigatórios"""
        required_fields = ["id", "timestamp", "event", "session", "payload"]
        
        for field in required_fields:
            assert field in webhook_event, f"Campo '{field}' faltando no evento"

    def test_webhook_event_payload_is_dict(self, webhook_event):
        """Teste se payload é um dicionário"""
        assert isinstance(webhook_event["payload"], dict)

    def test_webhook_event_has_message_payload(self, webhook_event):
        """Teste se evento tem payload com mensagem"""
        payload = webhook_event["payload"]
        assert "body" in payload or "id" in payload

    def test_webhook_event_session_is_string(self, webhook_event):
        """Teste se session é string"""
        assert isinstance(webhook_event["session"], str)


class TestDataTypes:
    """Testes de tipos de dados"""

    def test_message_dict_structure(self, test_message):
        """Teste estrutura de dicionário da mensagem"""
        assert isinstance(test_message, dict)
        assert len(test_message) > 0

    def test_webhook_dict_structure(self, webhook_event):
        """Teste estrutura de dicionário do webhook"""
        assert isinstance(webhook_event, dict)
        assert len(webhook_event) > 0

    def test_message_optional_fields_types(self, test_message):
        """Teste tipos de campos opcionais"""
        if "hasMedia" in test_message:
            assert isinstance(test_message["hasMedia"], bool)
        
        if "ack" in test_message:
            assert isinstance(test_message["ack"], (int, type(None)))
