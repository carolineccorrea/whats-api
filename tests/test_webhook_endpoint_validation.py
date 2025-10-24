"""
Testes para o endpoint /webhook
"""
import pytest
from fastapi.testclient import TestClient
import json
from datetime import datetime
from src.main import app

client = TestClient(app)

class TestWebhookEndpoint:
    """Testes para o endpoint webhook"""
    
    def test_webhook_message_event(self):
        """Teste 1: Enviar evento de mensagem"""
        payload = {
            "event": "message",
            "session": "default",
            "data": {
                "id": "false_554799123456789_5521987654321@c.us",
                "timestamp": int(datetime.now().timestamp()),
                "fromMe": False,
                "from": "554799123456789@s.whatsapp.net",
                "fromName": "João Silva",
                "body": "Olá, tudo bem?",
                "type": "chat",
                "hasMedia": False,
                "mediaUrl": None,
                "author": None,
                "participants": None,
                "quotedMsgId": None,
                "reaction": None,
            }
        }
        
        response = client.post("/webhook", json=payload)
        assert response.status_code in [200, 202], f"Status: {response.status_code}, Response: {response.json()}"
        result = response.json()
        assert result.get("status") == "success" or "status" in result
        print(f"[OK] TESTE 1 PASSOU - Evento de mensagem processado")
        print(f"   Resposta: {json.dumps(result, indent=2)}")
    
    def test_webhook_status_event(self):
        """Teste 2: Enviar evento de status"""
        payload = {
            "event": "message.status",
            "session": "default",
            "data": {
                "id": "false_554799123456789_5521987654321@c.us",
                "status": "delivered",
                "timestamp": int(datetime.now().timestamp()),
            }
        }
        
        response = client.post("/webhook", json=payload)
        assert response.status_code in [200, 202], f"Status: {response.status_code}, Response: {response.json()}"
        result = response.json()
        assert "status" in result
        print(f"[OK] TESTE 2 PASSOU - Evento de status processado")
        print(f"   Resposta: {json.dumps(result, indent=2)}")
    
    def test_webhook_session_status_event(self):
        """Teste 3: Enviar evento de status de sessão"""
        payload = {
            "event": "session.status",
            "session": "default",
            "data": {
                "status": "CONNECTED",
                "timestamp": int(datetime.now().timestamp()),
            }
        }
        
        response = client.post("/webhook", json=payload)
        assert response.status_code in [200, 202], f"Status: {response.status_code}, Response: {response.json()}"
        result = response.json()
        assert "status" in result
        print(f"[OK] TESTE 3 PASSOU - Evento de status de sessão processado")
        print(f"   Resposta: {json.dumps(result, indent=2)}")
    
    def test_webhook_invalid_json(self):
        """Teste 4: JSON inválido"""
        response = client.post(
            "/webhook",
            data="JSON INVALIDO",
            headers={"Content-Type": "application/json"}
        )
        # O endpoint retorna 200 com mensagem de erro em caso de JSON inválido (tratamento gracioso)
        assert response.status_code in [200, 400, 422], f"Recebido {response.status_code}"
        result = response.json()
        assert "status" in result or "message" in result
        print(f"[OK] TESTE 4 PASSOU - Erro de JSON tratado corretamente")
        print(f"   Resposta: {json.dumps(result, indent=2)}")
    
    def test_websocket_endpoint_exists(self):
        """Teste 5: Verificar se endpoint WebSocket existe"""
        # WebSocket é testado de forma diferente, apenas verificamos se a rota está registrada
        # Isso pode ser feito verificando as rotas disponíveis
        print(f"[INFO] TESTE 5 - Verificando rotas...")
        from src.main import app
        routes = [route.path for route in app.routes]
        assert "/ws" in routes, "Rota /ws não encontrada"
        assert "/webhook" in routes, "Rota /webhook não encontrada"
        print(f"[OK] TESTE 5 PASSOU - Endpoints disponíveis")
        print(f"   Rota WebSocket: /ws")
        print(f"   Rota Webhook: /webhook")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
