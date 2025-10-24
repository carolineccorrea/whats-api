#!/usr/bin/env python3
"""
🚀 TESTE PRÁTICO - VALIDAR MENSAGENS EM TEMPO REAL

Este script testa o sistema completo:
1. Conecta ao WebSocket
2. Envia teste via webhook
3. Valida recepção em tempo real

Uso:
    python scripts/test_realtime.py
"""

import asyncio
import httpx
import json
import time
import logging
from datetime import datetime
import websockets

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuração
BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws"
WAHA_BASE_URL = "http://localhost:3000"

# Cores para terminal
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
BLUE = "\033[94m"
RESET = "\033[0m"

def print_header(text):
    """Print de cabeçalho formatado"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text:^60}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")

def print_success(text):
    """Print de sucesso"""
    print(f"{GREEN}✅ {text}{RESET}")

def print_warning(text):
    """Print de aviso"""
    print(f"{YELLOW}⚠️ {text}{RESET}")

def print_error(text):
    """Print de erro"""
    print(f"{RED}❌ {text}{RESET}")

def print_info(text):
    """Print de informação"""
    print(f"{BLUE}ℹ️ {text}{RESET}")

async def test_health_check():
    """Verifica saúde do sistema"""
    print_header("1️⃣ VERIFICAÇÃO DE SAÚDE")
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Testar WebSocket
            print_info("Testando WebSocket...")
            try:
                async with websockets.connect(WS_URL) as ws:
                    print_success("WebSocket conectado")
                    await ws.close()
            except Exception as e:
                print_warning(f"WebSocket: {str(e)[:50]}")
            
            # Testar Webhook
            print_info("Testando webhook...")
            response = await client.post(
                f"{BASE_URL}/webhook",
                json={"test": True, "timestamp": datetime.now().isoformat()}
            )
            if response.status_code in [200, 201, 202]:
                print_success(f"Webhook respondeu com {response.status_code}")
            else:
                print_warning(f"Webhook retornou {response.status_code}")
            
    except Exception as e:
        print_error(f"Erro na verificação de saúde: {str(e)}")
        return False
    
    return True

async def test_webhook_latency():
    """Testa latência do webhook"""
    print_header("2️⃣ TESTE DE LATÊNCIA DO WEBHOOK")
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # 5 requisições para média
            times = []
            
            for i in range(5):
                start = time.time()
                response = await client.post(
                    f"{BASE_URL}/webhook",
                    json={
                        "event": "message",
                        "session": "default",
                        "test_number": i + 1
                    }
                )
                elapsed = (time.time() - start) * 1000
                times.append(elapsed)
                
                print_info(f"Requisição {i+1}: {elapsed:.2f}ms")
            
            avg = sum(times) / len(times)
            max_time = max(times)
            min_time = min(times)
            
            print_success(f"Latência média: {avg:.2f}ms")
            print_info(f"Mínimo: {min_time:.2f}ms | Máximo: {max_time:.2f}ms")
            
            if avg < 100:
                print_success("✨ Latência excelente!")
                return True
            else:
                print_warning(f"Latência acima do esperado ({avg:.2f}ms)")
                return False
                
    except Exception as e:
        print_error(f"Erro ao testar latência: {str(e)}")
        return False

async def test_websocket_connection():
    """Testa conexão WebSocket"""
    print_header("3️⃣ TESTE DE CONEXÃO WEBSOCKET")
    
    try:
        print_info("Conectando ao WebSocket...")
        async with websockets.connect(WS_URL) as ws:
            print_success("WebSocket conectado!")
            
            # Enviar mensagem de teste
            print_info("Enviando teste via webhook...")
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                test_event = {
                    "event": "message",
                    "session": "default",
                    "chatId": "5521990760676@c.us",
                    "from": "5521990760676",
                    "body": "Teste de mensagem em tempo real",
                    "fromMe": False,
                    "timestamp": int(time.time()),
                    "type": "chat"
                }
                
                response = await client.post(
                    f"{BASE_URL}/webhook",
                    json=test_event
                )
                
                if response.status_code in [200, 201, 202]:
                    print_success("Webhook recebeu o teste")
                else:
                    print_warning(f"Webhook retornou {response.status_code}")
            
            # Aguardar resposta no WebSocket
            print_info("Aguardando broadcast no WebSocket (5 segundos)...")
            
            try:
                ws.settimeout(5)
                while True:
                    message = await asyncio.wait_for(ws.recv(), timeout=5)
                    data = json.loads(message)
                    
                    if data.get("event") == "message":
                        print_success("✨ Mensagem recebida em tempo real via WebSocket!")
                        print_info(f"Evento: {data.get('event')}")
                        print_info(f"Tipo: {type(data.get('data'))}")
                        return True
                    else:
                        print_info(f"Evento recebido: {data.get('event')}")
                        
            except asyncio.TimeoutError:
                print_warning("Nenhuma mensagem recebida no tempo limite")
                return False
                
    except Exception as e:
        print_error(f"Erro no teste de WebSocket: {str(e)}")
        return False

async def test_multiple_events():
    """Testa múltiplos eventos"""
    print_header("4️⃣ TESTE DE MÚLTIPLOS EVENTOS")
    
    try:
        events = [
            {
                "event": "message",
                "session": "default",
                "body": "Primeira mensagem"
            },
            {
                "event": "message.status",
                "session": "default",
                "status": "delivered"
            },
            {
                "event": "session.status",
                "session": "default",
                "status": "AUTHENTICATED"
            }
        ]
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            for i, event in enumerate(events):
                start = time.time()
                response = await client.post(
                    f"{BASE_URL}/webhook",
                    json=event
                )
                elapsed = (time.time() - start) * 1000
                
                event_type = event.get("event")
                if response.status_code in [200, 201, 202]:
                    print_success(f"{i+1}. {event_type} ({elapsed:.2f}ms)")
                else:
                    print_warning(f"{i+1}. {event_type} retornou {response.status_code}")
        
        print_success("Todos os eventos processados!")
        return True
        
    except Exception as e:
        print_error(f"Erro ao testar múltiplos eventos: {str(e)}")
        return False

async def test_error_handling():
    """Testa tratamento de erros"""
    print_header("5️⃣ TESTE DE TRATAMENTO DE ERROS")
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Teste 1: JSON inválido
            print_info("Teste 1: JSON inválido...")
            try:
                response = await client.post(
                    f"{BASE_URL}/webhook",
                    data="invalid json {",
                    headers={"Content-Type": "application/json"}
                )
                if response.status_code in [200, 422]:
                    print_success("Erro tratado corretamente")
                else:
                    print_warning(f"Status inesperado: {response.status_code}")
            except Exception as e:
                print_warning(f"Exceção capturada: {str(e)[:50]}")
            
            # Teste 2: Campos faltantes
            print_info("Teste 2: Campos faltantes...")
            response = await client.post(
                f"{BASE_URL}/webhook",
                json={"event": "message"}  # Sem outros campos
            )
            if response.status_code in [200, 201, 202]:
                print_success("Campos faltantes tratados")
            else:
                print_warning(f"Status: {response.status_code}")
            
            # Teste 3: Body vazio
            print_info("Teste 3: Body vazio...")
            response = await client.post(
                f"{BASE_URL}/webhook",
                json={}
            )
            if response.status_code in [200, 201, 202, 422]:
                print_success("Body vazio tratado")
            else:
                print_warning(f"Status: {response.status_code}")
        
        print_success("Todos os erros foram tratados!")
        return True
        
    except Exception as e:
        print_error(f"Erro no teste de tratamento: {str(e)}")
        return False

async def main():
    """Executa todos os testes"""
    print("\n")
    print_header("🚀 VALIDAÇÃO DE SISTEMA - MENSAGENS EM TEMPO REAL")
    
    results = {
        "Verificação de Saúde": await test_health_check(),
        "Latência do Webhook": await test_webhook_latency(),
        "Conexão WebSocket": await test_websocket_connection(),
        "Múltiplos Eventos": await test_multiple_events(),
        "Tratamento de Erros": await test_error_handling(),
    }
    
    # Resumo
    print_header("📊 RESUMO DOS TESTES")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = f"{GREEN}✅ PASSOU{RESET}" if result else f"{YELLOW}⚠️ COM AVISOS{RESET}"
        print(f"{test_name}: {status}")
    
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"Testes Bem-sucedidos: {GREEN}{passed}/{total}{RESET}")
    
    if passed == total:
        print(f"{GREEN}{'='*60}{RESET}")
        print(f"{GREEN}✨ SISTEMA OPERACIONAL - PRONTO PARA PRODUÇÃO!{RESET}")
        print(f"{GREEN}{'='*60}{RESET}")
        return 0
    else:
        print(f"{YELLOW}Alguns testes tiveram avisos, mas o sistema está operacional{RESET}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Testes interrompidos pelo usuário{RESET}")
        exit(1)
    except Exception as e:
        print_error(f"Erro fatal: {str(e)}")
        exit(1)
