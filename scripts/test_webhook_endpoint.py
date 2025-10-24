"""
Script para testar o endpoint /webhook
"""
import requests
import json
from datetime import datetime

# Configuração
BASE_URL = "http://localhost:8000"
WEBHOOK_ENDPOINT = f"{BASE_URL}/webhook"

print("=" * 80)
print("🧪 TESTE DO ENDPOINT /webhook")
print("=" * 80)
print()

# ✅ Teste 1: Simular um evento de mensagem do WAHA
print("📨 TESTE 1: Enviando evento de mensagem...")
print("-" * 80)

message_event = {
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

print("Payload enviado:")
print(json.dumps(message_event, indent=2))
print()

try:
    response = requests.post(WEBHOOK_ENDPOINT, json=message_event, timeout=10)
    print(f"✅ Status Code: {response.status_code}")
    print(f"✅ Resposta: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"❌ Erro: {e}")

print()
print()

# ✅ Teste 2: Simular um evento de status de mensagem
print("📍 TESTE 2: Enviando evento de status de mensagem...")
print("-" * 80)

status_event = {
    "event": "message.status",
    "session": "default",
    "data": {
        "id": "false_554799123456789_5521987654321@c.us",
        "status": "delivered",
        "timestamp": int(datetime.now().timestamp()),
    }
}

print("Payload enviado:")
print(json.dumps(status_event, indent=2))
print()

try:
    response = requests.post(WEBHOOK_ENDPOINT, json=status_event, timeout=10)
    print(f"✅ Status Code: {response.status_code}")
    print(f"✅ Resposta: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"❌ Erro: {e}")

print()
print()

# ✅ Teste 3: Simular um evento de status de sessão
print("🔄 TESTE 3: Enviando evento de status de sessão...")
print("-" * 80)

session_event = {
    "event": "session.status",
    "session": "default",
    "data": {
        "status": "CONNECTED",
        "timestamp": int(datetime.now().timestamp()),
    }
}

print("Payload enviado:")
print(json.dumps(session_event, indent=2))
print()

try:
    response = requests.post(WEBHOOK_ENDPOINT, json=session_event, timeout=10)
    print(f"✅ Status Code: {response.status_code}")
    print(f"✅ Resposta: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"❌ Erro: {e}")

print()
print()

# ✅ Teste 4: JSON inválido (erro esperado)
print("⚠️ TESTE 4: Enviando JSON inválido (erro esperado)...")
print("-" * 80)

try:
    response = requests.post(WEBHOOK_ENDPOINT, data="JSON INVÁLIDO", timeout=10)
    print(f"✅ Status Code: {response.status_code}")
    print(f"✅ Resposta: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"❌ Erro: {e}")

print()
print()

# ✅ Teste 5: Verificar se o endpoint existe (GET)
print("🔍 TESTE 5: Verificando disponibilidade do endpoint (GET)...")
print("-" * 80)

try:
    response = requests.get(WEBHOOK_ENDPOINT, timeout=10)
    print(f"Status Code: {response.status_code}")
    print(f"Resposta: {response.text}")
except Exception as e:
    print(f"Erro: {e}")

print()
print("=" * 80)
print("✅ TESTES COMPLETADOS")
print("=" * 80)
