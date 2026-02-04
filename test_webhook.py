#!/usr/bin/env python3
"""
Script para testar o webhook do WAHA
"""
import requests
import json

API_URL = "https://wpp-api-dev-904720679240.us-central1.run.app"

def test_webhook():
    """Envia um evento de teste para o webhook"""
    
    # Simula um evento de mensagem recebida do WAHA
    webhook_payload = {
        "event": "message",
        "session": "default",
        "id": "test_webhook_123",
        "timestamp": 1770226745000,
        "payload": {
            "id": "3EB0B6B533F3EA7E50D1007E1B0D",
            "from": "5521999999999@c.us",
            "to": "5521990760676@c.us",
            "fromMe": False,
            "body": "Oi! Testando webhook 🚀",
            "timestamp": 1770226745,
            "hasMedia": False,
            "type": "chat"
        }
    }
    
    print("🔔 Enviando webhook de teste...")
    print(f"Payload: {json.dumps(webhook_payload, indent=2)}\n")
    
    try:
        response = requests.post(
            f"{API_URL}/webhook",
            json=webhook_payload,
            timeout=10
        )
        
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}\n")
        
        if response.status_code == 200:
            print("✅ Webhook recebido com sucesso!")
            print("Se você tem uma conexão WebSocket aberta, deveria receber a mensagem!")
        else:
            print("❌ Erro ao enviar webhook")
            
    except Exception as e:
        print(f"❌ Erro: {e}")

if __name__ == "__main__":
    test_webhook()
