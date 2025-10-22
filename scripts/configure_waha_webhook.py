#!/usr/bin/env python3

import asyncio
import httpx
import sys
import os

# Adiciona o diretório raiz ao path para importações
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings

async def configure_waha_webhook():
    """Configura o webhook no WAHA para enviar eventos para nossa API"""
    
    waha_base_url = settings.WAHA_BASE_URL.rstrip("/")
    api_key = settings.WAHA_API_KEY
    
    # URL do webhook apontando para nossa API
    webhook_url = "http://wpp-api-1:8000/webhook"  # Nome do container no Docker
    
    headers = {"X-Api-Key": api_key} if api_key else {}
    
    # Configuração do webhook
    webhook_config = {
        "url": webhook_url,
        "events": [
            "message",
            "message.status",
            "session.status",
            "group.join",
            "group.leave"
        ]
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"🔗 Configurando webhook no WAHA...")
            print(f"   WAHA URL: {waha_base_url}")
            print(f"   Webhook URL: {webhook_url}")
            print(f"   Eventos: {webhook_config['events']}")
            
            # Configurar webhook para a sessão default
            response = await client.post(
                f"{waha_base_url}/api/default/webhooks",
                json=webhook_config,
                headers=headers
            )
            
            print(f"📊 Status: {response.status_code}")
            
            if response.status_code == 201:
                result = response.json()
                print(f"✅ Webhook configurado com sucesso!")
                print(f"   ID: {result.get('id', 'N/A')}")
                print(f"   URL: {result.get('url', 'N/A')}")
                print(f"   Eventos: {result.get('events', [])}")
            else:
                print(f"❌ Erro ao configurar webhook: {response.text}")
                
        except Exception as e:
            print(f"❌ Erro: {e}")

if __name__ == "__main__":
    asyncio.run(configure_waha_webhook())