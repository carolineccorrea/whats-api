#!/usr/bin/env python3
"""
Script para monitorar logs do Redis, Webhook e WebSocket em tempo real.
Integra GCP Cloud Logging e oferece visualização em tempo real.
"""

import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime
from typing import Optional

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Cores para terminal
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def print_header(text: str):
    """Imprime cabeçalho formatado"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")

def print_info(text: str):
    """Imprime informação"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Colors.CYAN}[{timestamp}]{Colors.RESET} {text}")

def print_success(text: str):
    """Imprime sucesso"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Colors.GREEN}✅ [{timestamp}]{Colors.RESET} {text}")

def print_error(text: str):
    """Imprime erro"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Colors.RED}❌ [{timestamp}]{Colors.RESET} {text}")

def print_warning(text: str):
    """Imprime aviso"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{Colors.YELLOW}⚠️ [{timestamp}]{Colors.RESET} {text}")

# ============================================================================
# MONITORES DE LOG
# ============================================================================

def monitor_gcp_logs():
    """Monitora logs do GCP Cloud Run em tempo real"""
    print_header("🔍 Monitorando Logs do GCP Cloud Run")
    
    print_info("Conectando ao GCP Cloud Logging...")
    print_info("Verifique se você está autenticado: gcloud auth login")
    
    try:
        # Verificar autenticação
        result = subprocess.run(
            ["gcloud", "auth", "list"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if "ACTIVE" in result.stdout:
            print_success("Autenticação GCP verificada")
        else:
            print_warning("GCP não autenticado, execute: gcloud auth login")
            return
        
        # Construir filtro
        filters = [
            'resource.type="cloud_run_revision"',
            '(jsonPayload.logger_name="redis_cache" OR jsonPayload.logger_name="message_history_cache" OR jsonPayload.logger_name="webhook_event_handler")'
        ]
        
        filter_str = ' AND '.join(filters)
        
        print_info(f"Filtro aplicado:")
        print(f"  {filter_str}\n")
        
        print_success("Seguindo logs em tempo real (Ctrl+C para parar)...\n")
        
        # Executar comando gcloud
        cmd = [
            "gcloud", "logging", "read",
            filter_str,
            "--limit", "50",
            "--follow",
            "--format", "json"
        ]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        import json
        for line in process.stdout:
            try:
                entry = json.loads(line.strip())
                timestamp = entry.get("timestamp", "")
                severity = entry.get("severity", "INFO")
                message = entry.get("jsonPayload", {}).get("message", "")
                logger_name = entry.get("jsonPayload", {}).get("logger_name", "")
                
                # Colorir baseado em severity
                if severity == "ERROR":
                    color = Colors.RED
                    emoji = "❌"
                elif severity == "WARNING":
                    color = Colors.YELLOW
                    emoji = "⚠️"
                else:
                    color = Colors.GREEN
                    emoji = "✅"
                
                print(f"{emoji} {color}[{logger_name}]{Colors.RESET} {message}")
                
            except json.JSONDecodeError:
                print(line.rstrip())
        
        process.wait()
        
    except FileNotFoundError:
        print_error("gcloud CLI não instalado")
        print_info("Instale com: curl https://sdk.cloud.google.com | bash")
    except KeyboardInterrupt:
        print_warning("\nMonitoramento interrompido pelo usuário")
    except Exception as e:
        print_error(f"Erro ao monitorar GCP: {e}")

def monitor_local_logs():
    """Monitora logs locais do aplicativo"""
    print_header("📝 Monitorando Logs Locais")
    
    log_file = Path("/Users/caroline/Desktop/Projects/wpp-api/logs/app.log")
    
    if not log_file.exists():
        print_warning(f"Arquivo de log não encontrado: {log_file}")
        print_info("Criando diretório de logs...")
        log_file.parent.mkdir(parents=True, exist_ok=True)
        print_success("Diretório criado")
    else:
        print_success(f"Monitorando: {log_file}")
    
    try:
        print_info("Seguindo logs em tempo real (Ctrl+C para parar)...\n")
        
        # Usar tail para monitorar
        cmd = ["tail", "-f", str(log_file)]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        for line in process.stdout:
            line = line.rstrip()
            
            # Colorir baseado em conteúdo
            if "ERROR" in line or "❌" in line:
                print(f"{Colors.RED}{line}{Colors.RESET}")
            elif "WARNING" in line or "⚠️" in line:
                print(f"{Colors.YELLOW}{line}{Colors.RESET}")
            elif "✅" in line or "SUCCESS" in line:
                print(f"{Colors.GREEN}{line}{Colors.RESET}")
            elif "REDIS" in line or "redis" in line:
                print(f"{Colors.CYAN}{line}{Colors.RESET}")
            else:
                print(line)
        
        process.wait()
        
    except FileNotFoundError:
        print_error("tail não disponível neste sistema")
    except KeyboardInterrupt:
        print_warning("\nMonitoramento interrompido pelo usuário")
    except Exception as e:
        print_error(f"Erro ao monitorar logs locais: {e}")

# ============================================================================
# VERIFICAÇÕES DE INTEGRIDADE
# ============================================================================

def check_upstash_health():
    """Verifica saúde do Upstash Redis"""
    print_header("🏥 Verificação de Saúde - Upstash Redis")
    
    try:
        from src.config import settings
        
        if not settings.UPSTASH_REDIS_REST_URL:
            print_error("UPSTASH_REDIS_REST_URL não configurado")
            return False
        
        from src.infrastructure.cache.message_history_cache import MessageHistoryCache
        
        cache = MessageHistoryCache(
            rest_url=settings.UPSTASH_REDIS_REST_URL,
            rest_token=settings.UPSTASH_REDIS_REST_TOKEN
        )
        
        if cache._initialized:
            print_success("Upstash Redis: ONLINE")
            
            # Tentar operação
            try:
                cache._redis.ping()
                print_success("Ping ao Upstash: OK")
            except:
                print_error("Ping ao Upstash: FALHOU")
                return False
            
            return True
        else:
            print_error("Upstash Redis: OFFLINE")
            return False
            
    except Exception as e:
        print_error(f"Erro ao verificar Upstash: {e}")
        return False

def check_webhook_health():
    """Verifica saúde do webhook"""
    print_header("🔗 Verificação de Saúde - Webhook")
    
    try:
        from src.config import settings
        import httpx
        
        webhook_url = settings.WEBHOOK_URL
        print_info(f"Webhook URL: {webhook_url}")
        
        # Tentar ping (GET com timeout curto)
        try:
            with httpx.Client(timeout=5) as client:
                response = client.get(f"http://localhost:8000/api/health", follow_redirects=True)
                
                if response.status_code in [200, 405, 404]:  # 405 se endpoint não existe, mas servidor responde
                    print_success("Webhook server: ONLINE")
                    return True
                else:
                    print_warning(f"Webhook server: status {response.status_code}")
                    return False
                    
        except Exception as e:
            print_error(f"Webhook server: OFFLINE ({e})")
            return False
            
    except Exception as e:
        print_error(f"Erro ao verificar webhook: {e}")
        return False

def check_websocket_health():
    """Verifica saúde do WebSocket"""
    print_header("📡 Verificação de Saúde - WebSocket")
    
    print_info("Verificando configuração do WebSocket...")
    
    try:
        from src.config import settings
        from src.infrastructure.websocket.websocket_manager import manager
        
        ws_endpoint = "ws://localhost:8000/api/ws"
        print_info(f"WebSocket Endpoint: {ws_endpoint}")
        
        # Verificar manager
        if manager:
            print_success("WebSocket Manager: INICIALIZADO")
            
            # Stats
            stats = manager.get_stats()
            print_info(f"Conexões ativas: {stats.get('active_connections', 0)}")
            print_info(f"Event handlers registrados: {len(stats.get('registered_event_types', []))}")
            
            return True
        else:
            print_error("WebSocket Manager: NÃO INICIALIZADO")
            return False
            
    except Exception as e:
        print_error(f"Erro ao verificar WebSocket: {e}")
        return False

# ============================================================================
# MENU INTERATIVO
# ============================================================================

def show_menu():
    """Exibe menu interativo"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}🔧 MONITORAMENTO DE LOGS E INTEGRIDADE - WPP API{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")
    
    print(f"{Colors.CYAN}Selecione uma opção:{Colors.RESET}")
    print(f"  {Colors.BOLD}1{Colors.RESET} - Monitorar logs do GCP Cloud Run")
    print(f"  {Colors.BOLD}2{Colors.RESET} - Monitorar logs locais")
    print(f"  {Colors.BOLD}3{Colors.RESET} - Verificação de saúde (todos os serviços)")
    print(f"  {Colors.BOLD}4{Colors.RESET} - Verificar Upstash Redis")
    print(f"  {Colors.BOLD}5{Colors.RESET} - Verificar Webhook")
    print(f"  {Colors.BOLD}6{Colors.RESET} - Verificar WebSocket")
    print(f"  {Colors.BOLD}7{Colors.RESET} - Executar testes completos")
    print(f"  {Colors.BOLD}8{Colors.RESET} - Sair")
    print()

def main():
    """Função principal"""
    while True:
        show_menu()
        
        try:
            choice = input(f"{Colors.BOLD}Digite sua escolha (1-8): {Colors.RESET}").strip()
            
            if choice == "1":
                monitor_gcp_logs()
            elif choice == "2":
                monitor_local_logs()
            elif choice == "3":
                print_header("🏥 Verificação Completa de Saúde")
                upstash_ok = check_upstash_health()
                print()
                webhook_ok = check_webhook_health()
                print()
                websocket_ok = check_websocket_health()
                
                print_header("📊 Resultado Final")
                print(f"  Upstash Redis: {'✅ OK' if upstash_ok else '❌ FALHOU'}")
                print(f"  Webhook: {'✅ OK' if webhook_ok else '❌ FALHOU'}")
                print(f"  WebSocket: {'✅ OK' if websocket_ok else '❌ FALHOU'}")
                
                if upstash_ok and webhook_ok and websocket_ok:
                    print_success("Todos os serviços estão ONLINE!")
                else:
                    print_error("Alguns serviços estão OFFLINE")
                    
            elif choice == "4":
                check_upstash_health()
            elif choice == "5":
                check_webhook_health()
            elif choice == "6":
                check_websocket_health()
            elif choice == "7":
                print_info("Executando testes completos...")
                try:
                    subprocess.run([sys.executable, "test_redis_integration.py"], check=True)
                except Exception as e:
                    print_error(f"Erro ao executar testes: {e}")
            elif choice == "8":
                print_info("Encerrando...")
                break
            else:
                print_warning("Opção inválida, tente novamente")
                
        except KeyboardInterrupt:
            print_warning("\nEncerrando...")
            break
        except Exception as e:
            print_error(f"Erro: {e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Programa interrompido pelo usuário{Colors.RESET}\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}Erro fatal: {e}{Colors.RESET}\n")
        sys.exit(1)
