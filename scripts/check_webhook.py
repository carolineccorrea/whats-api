#!/usr/bin/env python3
"""
Script para verificar a configuração do webhook no WAHA
"""

import asyncio
import httpx
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import settings

async def check_webhook_config():
    """Verifica a configuração atual do webhook no WAHA"""
    
    waha_base_url = settings.WAHA_BASE_URL.rstrip("/")
    api_key = settings.WAHA_API_KEY
    headers = {"X-Api-Key": api_key} if api_key else {}
    
    print("="*60)
    print("🔍 VERIFICANDO CONFIGURAÇÃO DE WEBHOOK NO WAHA")
    print("="*60)
    print(f"\nWAHA URL: {waha_base_url}")
    print(f"API Key: {'Configurada' if api_key else 'Não configurada'}")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # 1. Verificar status da sessão
            print("\n📊 1. Verificando status da sessão...")
            response = await client.get(
                f"{waha_base_url}/api/sessions/default",
                headers=headers
            )
            
            if response.status_code == 200:
                session_data = response.json()
                print(f"   ✅ Sessão: {session_data.get('name', 'default')}")
                print(f"   Status: {session_data.get('status', 'unknown')}")
                
                # Verificar configuração de webhook
                config = session_data.get('config', {})
                webhook_config = config.get('webhook', {})
                
                if webhook_config:
                    print(f"\n📡 2. Configuração de Webhook Atual:")
                    print(f"   URL: {webhook_config.get('url', 'Não configurada')}")
                    print(f"   Eventos: {webhook_config.get('events', [])}")
                else:
                    print(f"\n⚠️ 2. Webhook NÃO está configurado")
                    print(f"   Execute: python scripts/configure_waha_webhook.py")
            else:
                print(f"   ❌ Erro: {response.status_code} - {response.text}")
            
            # 3. Testar conectividade com o endpoint webhook
            print(f"\n🔗 3. Testando endpoint do webhook...")
            try:
                webhook_test = await client.post(
                    "http://localhost:8000/webhook",
                    json={"event": "test", "message": "Test event"}
                )
                print(f"   ✅ Endpoint /webhook respondendo: {webhook_test.status_code}")
            except Exception as e:
                print(f"   ❌ Erro ao testar webhook endpoint: {e}")
            
            # 4. Verificar WebSocket
            print(f"\n🌐 4. WebSocket disponível em:")
            print(f"   ws://localhost:8000/ws")
            print(f"   Use: python tests/test_realtime_messages.py")
            
        except Exception as e:
            print(f"\n❌ Erro: {e}")

async def configure_webhook_if_needed():
    """Configura o webhook se ainda não estiver configurado"""
    
    waha_base_url = settings.WAHA_BASE_URL.rstrip("/")
    api_key = settings.WAHA_API_KEY
    headers = {"X-Api-Key": api_key} if api_key else {}
    
    # URL do webhook apontando para nossa API
    webhook_url = "http://wpp-api:8000/webhook"
    
    webhook_config = {
        "url": webhook_url,
        "events": [
            "message",
            "message.any",
            "message.ack",
            "message.reaction",
            "message.revoked",
            "session.status",
            "group.join",
            "group.leave"
        ]
    }
    
    print(f"\n🔧 Configurando webhook...")
    print(f"   URL: {webhook_url}")
    print(f"   Eventos: {len(webhook_config['events'])} tipos")
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            # Atualizar configuração da sessão com webhook usando PUT
            response = await client.put(
                f"{waha_base_url}/api/sessions/default",
                json={"config": {"webhook": webhook_config}},
                headers=headers
            )
            
            if response.status_code in [200, 201]:
                print(f"   ✅ Webhook configurado com sucesso!")
                return True
            else:
                print(f"   ⚠️ PUT falhou, tentando POST direto no endpoint de webhooks...")
                
                # Tentar endpoint específico de webhooks
                response2 = await client.post(
                    f"{waha_base_url}/api/webhooks",
                    json={
                        "session": "default",
                        **webhook_config
                    },
                    headers=headers
                )
                
                if response2.status_code in [200, 201]:
                    print(f"   ✅ Webhook configurado via endpoint /webhooks!")
                    return True
                else:
                    print(f"   ❌ Erro POST: {response2.status_code} - {response2.text}")
                    print(f"   ❌ Erro PUT anterior: {response.status_code} - {response.text}")
                    return False
                
        except Exception as e:
            print(f"   ❌ Erro: {e}")
            return False

async def main():
    """Função principal"""
    await check_webhook_config()
    
    print("\n" + "="*60)
    response = input("\n❓ Deseja configurar/atualizar o webhook agora? (s/n): ")
    
    if response.lower() in ['s', 'sim', 'y', 'yes']:
        success = await configure_webhook_if_needed()
        if success:
            print("\n✅ Configuração concluída!")
            print("\n📝 Próximos passos:")
            print("   1. Envie uma mensagem pelo WhatsApp")
            print("   2. Execute: python tests/test_realtime_messages.py")
            print("   3. Veja os eventos chegando em tempo real!")
    
    print("\n👋 Verificação finalizada\n")

if __name__ == "__main__":
    asyncio.run(main())
