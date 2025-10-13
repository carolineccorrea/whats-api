#!/usr/bin/env python3

import asyncio
import httpx
import json
from datetime import datetime

async def test_webhook_endpoint():
    """Testa o endpoint webhook enviando uma mensagem simulada"""
    
    webhook_url = "http://localhost:8000/webhook"
    
    # Simula uma mensagem recebida do WAHA
    test_event = {
        "event": "message",
        "chatId": "5521990760676@c.us",
        "from": "5521990760676@c.us", 
        "body": "Olá! Esta é uma mensagem de teste.",
        "timestamp": int(datetime.now().timestamp()),
        "session": "default",
        "type": "text"
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"📤 Enviando evento de teste para webhook...")
            print(f"   URL: {webhook_url}")
            print(f"   Evento: {json.dumps(test_event, indent=2)}")
            
            response = await client.post(webhook_url, json=test_event)
            
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Webhook funcionando!")
                print(f"   Resposta: {result}")
            else:
                print(f"❌ Erro no webhook: {response.text}")
                
        except Exception as e:
            print(f"❌ Erro: {e}")

if __name__ == "__main__":
    asyncio.run(test_webhook_endpoint())