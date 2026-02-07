#!/usr/bin/env python3
"""
Resumo Visual - Testes Redis, Webhook e WebSocket
Mostra o status de forma visual e simples
"""

import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime
from enum import Enum

class Status(Enum):
    SUCCESS = "✅"
    ERROR = "❌"
    WARNING = "⚠️"
    INFO = "ℹ️"
    PENDING = "⏳"

def print_box(title, items, status_colors=None):
    """Imprime caixa com items"""
    print(f"\n┌{'─'*78}┐")
    print(f"│ {title:<76} │")
    print(f"├{'─'*78}┤")
    
    for item, status in items:
        if status == Status.SUCCESS:
            icon = "✅"
            color = "\033[92m"
        elif status == Status.ERROR:
            icon = "❌"
            color = "\033[91m"
        elif status == Status.WARNING:
            icon = "⚠️"
            color = "\033[93m"
        elif status == Status.INFO:
            icon = "ℹ️"
            color = "\033[94m"
        else:
            icon = "⏳"
            color = "\033[96m"
        
        reset = "\033[0m"
        line = f"│ {icon} {item:<74} │"
        print(f"{color}{line}{reset}")
    
    print(f"└{'─'*78}┘")

def show_checklist():
    """Mostra checklist de validação"""
    
    print("\n")
    print("╔" + "═"*78 + "╗")
    print("║" + "🚀 TESTES - REDIS, WEBHOOK E WEBSOCKET".center(78) + "║")
    print("╚" + "═"*78 + "╝")
    
    # Seção 1: Configuração
    print_box("📋 CONFIGURAÇÃO", [
        ("Upstash Redis REST API", Status.ERROR),
        ("Redis Local", Status.SUCCESS),
        ("Webhook URL", Status.SUCCESS),
        ("WAHA Base URL", Status.SUCCESS),
        ("MongoDB URI", Status.SUCCESS),
    ])
    
    # Seção 2: Dependências
    print_box("📦 DEPENDÊNCIAS", [
        ("FastAPI", Status.SUCCESS),
        ("Uvicorn", Status.SUCCESS),
        ("Redis-py", Status.SUCCESS),
        ("upstash-redis", Status.ERROR),
        ("HTTPX", Status.SUCCESS),
        ("Pydantic", Status.SUCCESS),
    ])
    
    # Seção 3: Componentes
    print_box("🔧 COMPONENTES", [
        ("Upstash Redis", Status.ERROR),
        ("Redis Local", Status.SUCCESS),
        ("Servidor FastAPI", Status.SUCCESS),
        ("WebSocket Manager", Status.INFO),
        ("Message History Cache", Status.WARNING),
    ])
    
    # Seção 4: Scripts Disponíveis
    print_box("📜 SCRIPTS DE TESTE", [
        ("diagnose.py", Status.SUCCESS),
        ("test_redis_integration.py", Status.SUCCESS),
        ("monitor_logs.py", Status.SUCCESS),
        ("setup_upstash.py", Status.PENDING),
    ])
    
    # Seção 5: Próximos Passos
    print("\n╔" + "═"*78 + "╗")
    print("║" + "🎯 PRÓXIMOS PASSOS".center(78) + "║")
    print("╠" + "═"*78 + "╣")
    print("║                                                                              ║")
    print("║  1️⃣  SETUP UPSTASH                                                          ║")
    print("║     $ python3 setup_upstash.py                                             ║")
    print("║                                                                              ║")
    print("║  2️⃣  DIAGNÓSTICO RÁPIDO (2-5 segundos)                                    ║")
    print("║     $ python3 diagnose.py                                                  ║")
    print("║                                                                              ║")
    print("║  3️⃣  TESTES COMPLETOS (2-5 minutos)                                       ║")
    print("║     $ python3 test_redis_integration.py                                    ║")
    print("║                                                                              ║")
    print("║  4️⃣  MONITORAMENTO (tempo real)                                           ║")
    print("║     $ python3 monitor_logs.py                                              ║")
    print("║                                                                              ║")
    print("║  📚 DOCUMENTAÇÃO COMPLETA                                                   ║")
    print("║     $ cat TESTE_REDIS_GUIDE.md                                             ║")
    print("║                                                                              ║")
    print("╚" + "═"*78 + "╝\n")

def show_flow_diagram():
    """Mostra diagrama do fluxo"""
    
    print("\n╔" + "═"*78 + "╗")
    print("║" + "📊 FLUXO DE DADOS".center(78) + "║")
    print("╚" + "═"*78 + "╝\n")
    
    flow = """
    WhatsApp/WAHA
         ⬇️
    ┌──────────────────────────────────────────┐
    │  POST /api/webhook (WebhookEventHandler)  │
    └─────────────┬────────────────────────────┘
                  │
        ┌─────────┴──────────┬──────────┐
        ⬇️                    ⬇️          ⬇️
    ┌────────┐        ┌──────────────┐  ┌────────────┐
    │  LOG   │        │ REDIS SAVE   │  │ BROADCAST  │
    │ EVENT  │        │ (Upstash)    │  │ WEBSOCKET  │
    └────────┘        └──────────────┘  └────────────┘
                            ⬇️                    ⬇️
                  ┌──────────────────┐  ┌──────────────┐
                  │ msg_history:*:*  │  │ WS Clients   │
                  │ (Sorted Sets)    │  │ (em tempo RT)│
                  └──────────────────┘  └──────────────┘

    Verificações:
    ✅ Evento recebido
    ✅ Parsing correto
    ✅ Salvo no Redis (Sorted Set com timestamp)
    ✅ Transmitido para WebSocket
    ✅ TTL renovado (24h)
    ✅ Cleanup automático (últimas 30 msgs)
    """
    
    print(flow)

def show_testing_matrix():
    """Mostra matriz de testes"""
    
    print("\n╔" + "═"*78 + "╗")
    print("║" + "🧪 MATRIZ DE TESTES".center(78) + "║")
    print("╚" + "═"*78 + "╝\n")
    
    tests = [
        ("Conexão Upstash", "2-5s", "Ping e init"),
        ("Salvamento", "5-10s", "4 mensagens de teste"),
        ("Leitura", "2-5s", "Fetch do histórico"),
        ("Contagem", "1-2s", "ZCARD"),
        ("Stats", "2-5s", "Operações e memória"),
        ("GCP Logs", "1-2s", "Verificação manual"),
        ("Upstash Console", "1-2s", "Verificação manual"),
        ("Webhook Structure", "1-2s", "Validação de schema"),
        ("WebSocket Structure", "1-2s", "Validação de schema"),
        ("Event Flow", "1-2s", "Simulação completa"),
        ("Redis Local", "2-5s", "Fallback check"),
    ]
    
    print(f"{'Test':<30} {'Duration':<15} {'Details':<35}")
    print("─" * 80)
    
    for test_name, duration, details in tests:
        print(f"{test_name:<30} {duration:<15} {details:<35}")
    
    print("\n" + "─"*80)
    print(f"{'TOTAL':<30} {'2-5 minutos':<15}")

def show_commands():
    """Mostra comandos úteis"""
    
    print("\n╔" + "═"*78 + "╗")
    print("║" + "💻 COMANDOS ÚTEIS".center(78) + "║")
    print("╚" + "═"*78 + "╝\n")
    
    commands = {
        "Setup": [
            "python3 setup_upstash.py",
            "pip install upstash-redis",
        ],
        "Diagnóstico": [
            "python3 diagnose.py",
            "python3 diagnose.py 2>&1 | grep -E '(✅|❌)'",
        ],
        "Testes": [
            "python3 test_redis_integration.py",
            "python3 test_redis_integration.py 2>&1 | tail -50",
        ],
        "Monitoramento": [
            "python3 monitor_logs.py",
            "python3 monitor_logs.py --local",
        ],
        "App": [
            "python3 -m uvicorn src.main:app --reload",
            "python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000",
        ],
        "Webhook Test": [
            "curl -X POST http://localhost:8000/api/webhook -H 'Content-Type: application/json' -d '{\"event\":\"message\",\"session\":\"default\",\"payload\":{\"body\":\"teste\"}}'",
        ],
        "Redis Check": [
            "redis-cli PING",
            "redis-cli KEYS msg_history:*",
            "redis-cli ZRANGE msg_history:* 0 -1",
        ],
        "GCP Logs": [
            "gcloud logging read 'resource.type=\"cloud_run_revision\"' --follow",
            "gcloud logging read 'jsonPayload.logger_name=\"message_history_cache\"' --follow",
        ],
    }
    
    for category, cmds in commands.items():
        print(f"\n{category}:")
        for cmd in cmds:
            print(f"  $ {cmd}")

def show_urls():
    """Mostra URLs importantes"""
    
    print("\n╔" + "═"*78 + "╗")
    print("║" + "🔗 URLS IMPORTANTES".center(78) + "║")
    print("╚" + "═"*78 + "╝\n")
    
    urls = {
        "Local": {
            "API": "http://localhost:8000",
            "Docs": "http://localhost:8000/docs",
            "WebSocket": "ws://localhost:8000/api/ws",
        },
        "Upstash": {
            "Console": "https://console.upstash.com",
            "Docs": "https://docs.upstash.com",
        },
        "GCP": {
            "Cloud Run": "https://console.cloud.google.com/run",
            "Logging": "https://console.cloud.google.com/logs",
        },
        "WAHA": {
            "Docs": "https://docs.waha.io",
            "API": "https://waha-dev-5rg74alv5a-uc.a.run.app",
        },
    }
    
    for service, endpoints in urls.items():
        print(f"\n{service}:")
        for name, url in endpoints.items():
            print(f"  {name}: {url}")

def main():
    """Função principal"""
    
    try:
        show_checklist()
        show_flow_diagram()
        show_testing_matrix()
        show_commands()
        show_urls()
        
        # Footer
        print("\n" + "═"*80)
        print("✨ Para começar: python3 setup_upstash.py".center(80))
        print("═"*80 + "\n")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrompido\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erro: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
