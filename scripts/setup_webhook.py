#!/usr/bin/env python3
"""
Script para configurar o webhook no WAHA automaticamente.
Execute este script após iniciar os containers do Docker.
"""

import asyncio
import httpx
import json
import time
from typing import Optional
import sys

# Configurações
WAHA_BASE_URL = "http://localhost:3000"
WPP_API_URL = "http://localhost:8000"
WAHA_API_KEY = "f1415a892fd9406053d34a62424d0e6da189f3e0aab95a27c28b704fb60e1682d423b93e3cd1e3cf804c732226854069f06e14e774a4bcdbe3dfe93e0c0f0297"
SESSION_NAME = "default"

# Para Docker Compose
WAHA_DOCKER_URL = "http://waha:3000"
WPP_API_DOCKER_URL = "http://wpp-api:8000"

# Cores para output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_success(msg: str):
    print(f"{Colors.OKGREEN}✅ {msg}{Colors.ENDC}")

def print_error(msg: str):
    print(f"{Colors.FAIL}❌ {msg}{Colors.ENDC}")

def print_info(msg: str):
    print(f"{Colors.OKBLUE}ℹ️  {msg}{Colors.ENDC}")

def print_warning(msg: str):
    print(f"{Colors.WARNING}⚠️  {msg}{Colors.ENDC}")

async def wait_for_service(url: str, timeout: int = 30) -> bool:
    """Aguarda um serviço ficar disponível"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=5)
                if response.status_code < 500:
                    return True
        except Exception:
            pass
        
        await asyncio.sleep(1)
    
    return False

async def check_waha_session(waha_url: str) -> bool:
    """Verifica se a sessão WAHA está pronta"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{waha_url}/api/sessions/{SESSION_NAME}",
                headers={"X-Api-Key": WAHA_API_KEY}
            )
            
            if response.status_code == 200:
                session_data = response.json()
                status = session_data.get("status", "unknown")
                print_info(f"Status da sessão WAHA: {status}")
                return status in ["READY", "WORKING"]
            
            return False
    except Exception as e:
        print_error(f"Erro ao verificar sessão: {str(e)}")
        return False

async def get_webhook_config(waha_url: str) -> Optional[dict]:
    """Obtém configuração atual do webhook"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{waha_url}/api/sessions/{SESSION_NAME}/webhook",
                headers={"X-Api-Key": WAHA_API_KEY}
            )
            
            if response.status_code == 200:
                return response.json()
            
            return None
    except Exception as e:
        print_error(f"Erro ao obter webhook config: {str(e)}")
        return None

async def configure_webhook(waha_url: str, wpp_api_url: str) -> bool:
    """Configura o webhook no WAHA"""
    try:
        webhook_config = {
            "url": f"{wpp_api_url}/webhook",
            "events": [
                "message",           # Nova mensagem recebida
                "message.status",    # Status de entrega/leitura
                "session.status",    # Mudanças na sessão
                "group.join",        # Alguém entrou no grupo
                "group.leave"        # Alguém saiu do grupo
            ]
        }
        
        print_info(f"Configurando webhook em {waha_url}...")
        print_info(f"URL do webhook: {webhook_config['url']}")
        print_info(f"Eventos: {', '.join(webhook_config['events'])}")
        
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                f"{waha_url}/api/sessions/{SESSION_NAME}/webhook",
                headers={
                    "X-Api-Key": WAHA_API_KEY,
                    "Content-Type": "application/json"
                },
                json=webhook_config
            )
            
            print_info(f"Response status: {response.status_code}")
            print_info(f"Response body: {response.text}")
            
            if response.status_code in [200, 201]:
                print_success("Webhook configurado com sucesso!")
                return True
            else:
                print_error(f"Falha ao configurar webhook: {response.status_code}")
                return False
                
    except Exception as e:
        print_error(f"Erro ao configurar webhook: {str(e)}")
        return False

async def test_webhook(wpp_api_url: str) -> bool:
    """Testa o webhook enviando um evento de teste"""
    try:
        test_payload = {
            "event": "message",
            "session": SESSION_NAME,
            "chatId": "TEST_CHAT_ID",
            "messageId": "test_message_123",
            "from": "5511987654321@c.us",
            "body": "Mensagem de teste do webhook",
            "timestamp": int(time.time()),
            "type": "chat",
            "fromMe": False
        }
        
        print_info("Enviando evento de teste para o webhook...")
        
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                f"{wpp_api_url}/webhook",
                json=test_payload
            )
            
            if response.status_code == 200:
                print_success("Webhook respondeu corretamente!")
                return True
            else:
                print_error(f"Webhook retornou: {response.status_code}")
                return False
                
    except Exception as e:
        print_error(f"Erro ao testar webhook: {str(e)}")
        return False

async def main():
    """Executa todo o processo de configuração"""
    print(f"\n{Colors.BOLD}🚀 Configurador de Webhook WAHA{Colors.ENDC}\n")
    
    # Detectar ambiente
    print_info("Detectando ambiente...")
    is_docker = input("Está rodando em Docker Compose? (s/n): ").lower() == 's'
    
    waha_url = WAHA_DOCKER_URL if is_docker else WAHA_BASE_URL
    wpp_api_url = WPP_API_DOCKER_URL if is_docker else WPP_API_URL
    
    print_info(f"WAHA URL: {waha_url}")
    print_info(f"WPP API URL: {wpp_api_url}")
    
    # Aguardar serviços
    print_info("\n📡 Aguardando serviços ficarem disponíveis...")
    
    if not await wait_for_service(waha_url):
        print_error("WAHA não ficou disponível no tempo limite!")
        sys.exit(1)
    print_success("WAHA disponível!")
    
    if not await wait_for_service(wpp_api_url):
        print_error("WPP API não ficou disponível no tempo limite!")
        sys.exit(1)
    print_success("WPP API disponível!")
    
    # Verificar sessão
    print_info("\n🔍 Verificando sessão WAHA...")
    if not await check_waha_session(waha_url):
        print_warning("Sessão pode não estar pronta. Continuando mesmo assim...")
    
    # Verificar configuração atual
    print_info("\n📋 Obtendo configuração atual do webhook...")
    current_config = await get_webhook_config(waha_url)
    if current_config:
        print_info(f"Configuração atual: {json.dumps(current_config, indent=2)}")
    
    # Configurar webhook
    print_info("\n⚙️  Configurando novo webhook...")
    if await configure_webhook(waha_url, wpp_api_url):
        print_success("Webhook configurado com sucesso!")
        
        # Testar
        print_info("\n🧪 Testando webhook...")
        await asyncio.sleep(2)
        if await test_webhook(wpp_api_url):
            print_success("Tudo funcionando perfeitamente!")
            print(f"\n{Colors.BOLD}✨ Configuração Completa!{Colors.ENDC}")
            print_info("Você está pronto para receber mensagens em tempo real.")
            print_info("Conecte um cliente WebSocket em: ws://localhost:8000/ws")
        else:
            print_warning("Webhook configurado mas teste falhou.")
    else:
        print_error("Falha ao configurar webhook!")
        sys.exit(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_error("\n\nOperação cancelada pelo usuário.")
        sys.exit(1)
    except Exception as e:
        print_error(f"\nErro inesperado: {str(e)}")
        sys.exit(1)
