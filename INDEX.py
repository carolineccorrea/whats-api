#!/usr/bin/env python3
"""
📚 INDEX - Guia de Navegação para Testes Redis, Webhook e WebSocket
Todos os arquivos, recursos e como usá-los
"""

INDEX = {
    "🚀 COMEÇAR AQUI": {
        "descricao": "Por onde começar?",
        "arquivos": [
            {
                "nome": "SUMMARY.md",
                "tipo": "📄 Documento",
                "tempo": "5 min leitura",
                "conteudo": "Resumo executivo de tudo que foi testado",
                "usar_quando": "Quer visão geral rápida"
            },
            {
                "nome": "TESTS_SUMMARY.py",
                "tipo": "🎨 Script Visual",
                "tempo": "instant",
                "conteudo": "Dashboard visual com status de todos components",
                "usar_quando": "Quer ver status visual",
                "comando": "python3 TESTS_SUMMARY.py"
            },
            {
                "nome": "TEST_README.md",
                "tipo": "📖 Documentação",
                "tempo": "10 min leitura",
                "conteudo": "Quick start e instruções rápidas",
                "usar_quando": "Primeira vez testando"
            }
        ]
    },
    
    "🔧 SETUP E CONFIGURAÇÃO": {
        "descricao": "Configurar o ambiente",
        "arquivos": [
            {
                "nome": "setup_upstash.py",
                "tipo": "⚙️ Script Interativo",
                "tempo": "5-10 min",
                "conteudo": "Guia passo-a-passo para configurar Upstash Redis",
                "usar_quando": "Primeira vez com Upstash",
                "comando": "python3 setup_upstash.py",
                "passos": [
                    "Cria conta Upstash",
                    "Configura banco Redis",
                    "Obtém credenciais",
                    "Adiciona ao .env",
                    "Testa conexão"
                ]
            },
            {
                "nome": ".env",
                "tipo": "📄 Configuração",
                "tempo": "2 min",
                "conteudo": "Variáveis de ambiente necessárias",
                "usar_quando": "Precisa verificar/editar variáveis",
                "variaveis": [
                    "UPSTASH_REDIS_REST_URL",
                    "UPSTASH_REDIS_REST_TOKEN",
                    "REDIS_URL",
                    "WEBHOOK_URL"
                ]
            }
        ]
    },
    
    "🧪 TESTES": {
        "descricao": "Executar testes",
        "arquivos": [
            {
                "nome": "diagnose.py",
                "tipo": "🔍 Diagnóstico",
                "tempo": "1-2 segundos",
                "conteudo": "Diagnóstico rápido de 6 componentes",
                "usar_quando": "Quer status rápido",
                "comando": "python3 diagnose.py",
                "verifica": [
                    "Variáveis de Ambiente",
                    "Dependências",
                    "Upstash Redis",
                    "Redis Local",
                    "Servidor",
                    "Configurações"
                ]
            },
            {
                "nome": "test_redis_integration.py",
                "tipo": "✅ Testes Automatizados",
                "tempo": "2-5 minutos",
                "conteudo": "Suite completa com 11 testes",
                "usar_quando": "Quer validação completa",
                "comando": "python3 test_redis_integration.py",
                "testes": [
                    "TEST 1:  Conexão Upstash",
                    "TEST 2:  Salvamento de Mensagens",
                    "TEST 3:  Leitura de Histórico",
                    "TEST 4:  Contagem de Mensagens",
                    "TEST 5:  Estatísticas",
                    "TEST 6:  Logs GCP",
                    "TEST 7:  Upstash Console",
                    "TEST 8:  Webhook Integration",
                    "TEST 9:  WebSocket Integration",
                    "TEST 10: Event Flow",
                    "TEST 11: Redis Local"
                ]
            }
        ]
    },
    
    "📊 MONITORAMENTO": {
        "descricao": "Monitorar em tempo real",
        "arquivos": [
            {
                "nome": "monitor_logs.py",
                "tipo": "📡 Monitor Interativo",
                "tempo": "contínuo",
                "conteudo": "Menu interativo com 8 opções de monitoramento",
                "usar_quando": "Quer ver logs em tempo real",
                "comando": "python3 monitor_logs.py",
                "opcoes": [
                    "1 - GCP Cloud Run logs",
                    "2 - Logs locais",
                    "3 - Health check completo",
                    "4 - Upstash Redis",
                    "5 - Webhook",
                    "6 - WebSocket",
                    "7 - Testes",
                    "8 - Sair"
                ]
            }
        ]
    },
    
    "📚 DOCUMENTAÇÃO": {
        "descricao": "Guias e referências",
        "arquivos": [
            {
                "nome": "TESTE_REDIS_GUIDE.md",
                "tipo": "📖 Guia Completo",
                "tempo": "60 min leitura",
                "conteudo": "50+ páginas com tudo sobre testes",
                "usar_quando": "Precisa entender profundamente",
                "secoes": [
                    "Setup e Configuração",
                    "Testes Automatizados",
                    "Monitoramento de Logs",
                    "Verificação Manual",
                    "Troubleshooting",
                    "Fluxo de Dados",
                    "Checklist de Validação"
                ]
            },
            {
                "nome": "TEST_README.md",
                "tipo": "📖 Quick Start",
                "tempo": "10 min leitura",
                "conteudo": "Instruções rápidas e essenciais",
                "usar_quando": "Quer ir logo aos testes",
                "secoes": [
                    "Quick Start",
                    "O que está sendo testado",
                    "Solução de Problemas",
                    "Checklist"
                ]
            },
            {
                "nome": "SUMMARY.md",
                "tipo": "📄 Resumo Executivo",
                "tempo": "15 min leitura",
                "conteudo": "Status, fluxo de dados, métricas",
                "usar_quando": "Quer relatório executivo"
            }
        ]
    },
    
    "💻 CÓDIGO FONTE": {
        "descricao": "Implementação",
        "arquivos": [
            {
                "nome": "src/infrastructure/cache/redis_cache.py",
                "tipo": "🐍 Python",
                "conteudo": "Cache Redis local com async",
                "componentes": ["Get", "Set", "Delete", "Stats"]
            },
            {
                "nome": "src/infrastructure/cache/message_history_cache.py",
                "tipo": "🐍 Python",
                "conteudo": "Cache Upstash REST API (histórico)",
                "componentes": ["Save", "Read", "Trim", "Stats"]
            },
            {
                "nome": "src/infrastructure/cache/hybrid_cache.py",
                "tipo": "🐍 Python",
                "conteudo": "Cache híbrido L1+L2 com fallback",
                "componentes": ["Get L1", "Get L2", "Set Both", "Fallback"]
            },
            {
                "nome": "src/application/use_cases/webhook_event_handler.py",
                "tipo": "🐍 Python",
                "conteudo": "Processa eventos webhook do WAHA",
                "componentes": ["Handle event", "Save message", "Broadcast"]
            },
            {
                "nome": "src/infrastructure/websocket/websocket_manager.py",
                "tipo": "🐍 Python",
                "conteudo": "Gerencia conexões WebSocket",
                "componentes": ["Connect", "Disconnect", "Broadcast", "Cleanup"]
            }
        ]
    },
    
    "🔗 INTEGRAÇÕES EXTERNAS": {
        "descricao": "Serviços terceirizados",
        "servicos": [
            {
                "nome": "Upstash Redis",
                "tipo": "🔗 REST API",
                "url": "https://console.upstash.com",
                "docs": "https://docs.upstash.com",
                "usado_para": "Histórico de mensagens (30 últimas, TTL 24h)"
            },
            {
                "nome": "GCP Cloud Run",
                "tipo": "☁️ Plataforma",
                "url": "https://console.cloud.google.com/run",
                "logs": "https://console.cloud.google.com/logs",
                "usado_para": "Deploy da API"
            },
            {
                "nome": "GCP Cloud Logging",
                "tipo": "📊 Logging",
                "url": "https://console.cloud.google.com/logs",
                "docs": "https://cloud.google.com/logging/docs",
                "usado_para": "Monitoramento de logs"
            },
            {
                "nome": "WAHA",
                "tipo": "📱 WhatsApp",
                "url": "https://docs.waha.io",
                "api": "https://waha-dev-5rg74alv5a-uc.a.run.app",
                "usado_para": "Integração WhatsApp"
            }
        ]
    },
    
    "📝 FLUXO DE TRABALHO RECOMENDADO": {
        "descricao": "Ordem de execução sugerida",
        "passos": [
            {
                "num": 1,
                "titulo": "SETUP (1ª vez apenas)",
                "tempo": "5-10 min",
                "comando": "python3 setup_upstash.py",
                "resultado": "✅ Upstash configurado"
            },
            {
                "num": 2,
                "titulo": "DIAGNÓSTICO",
                "tempo": "1-2 seg",
                "comando": "python3 diagnose.py",
                "resultado": "✅ Status de 6 componentes"
            },
            {
                "num": 3,
                "titulo": "TESTES COMPLETOS",
                "tempo": "2-5 min",
                "comando": "python3 test_redis_integration.py",
                "resultado": "✅ 11/11 testes passaram"
            },
            {
                "num": 4,
                "titulo": "MONITORAMENTO",
                "tempo": "contínuo",
                "comando": "python3 monitor_logs.py",
                "resultado": "✅ Logs em tempo real"
            },
            {
                "num": 5,
                "titulo": "TESTES COM WAHA REAL",
                "tempo": "variável",
                "comando": "Enviar mensagens pelo WhatsApp",
                "resultado": "✅ Webhook recebe, Redis salva, WS transmite"
            }
        ]
    }
}

def print_index():
    """Imprime o índice formatado"""
    
    print("\n")
    print("╔" + "═"*78 + "╗")
    print("║" + "📚 ÍNDICE - TESTES REDIS, WEBHOOK E WEBSOCKET".center(78) + "║")
    print("╚" + "═"*78 + "╝\n")
    
    for section_name, section_data in INDEX.items():
        print(f"\n{section_name}")
        print(f"{section_data.get('descricao', '')}")
        print("─" * 80)
        
        if "arquivos" in section_data:
            for i, file in enumerate(section_data["arquivos"], 1):
                print(f"\n  {i}. {file['nome']}")
                time_str = f" | {file['tempo']}" if 'tempo' in file else ""
                print(f"     {file['tipo']}{time_str}")
                if "conteudo" in file:
                    print(f"     📝 {file['conteudo']}")
                
                if "usar_quando" in file:
                    print(f"     🎯 Usar quando: {file['usar_quando']}")
                
                if "comando" in file:
                    print(f"     ▶️  {file['comando']}")
                
                if "verifica" in file:
                    print(f"     ✓ Verifica:")
                    for item in file["verifica"]:
                        print(f"       • {item}")
                
                if "testes" in file:
                    print(f"     ✓ Testes:")
                    for test in file["testes"][:5]:
                        print(f"       • {test}")
                    if len(file["testes"]) > 5:
                        print(f"       • ... e {len(file['testes']) - 5} mais")
                
                if "opcoes" in file:
                    print(f"     ✓ Opções:")
                    for opt in file["opcoes"][:4]:
                        print(f"       • {opt}")
                    if len(file["opcoes"]) > 4:
                        print(f"       • ... e {len(file['opcoes']) - 4} mais")
                
                if "secoes" in file:
                    print(f"     ✓ Seções:")
                    for sec in file["secoes"]:
                        print(f"       • {sec}")
        
        elif "servicos" in section_data:
            for service in section_data["servicos"]:
                print(f"\n  • {service['nome']}")
                print(f"    {service['tipo']}")
                print(f"    URL: {service['url']}")
                print(f"    📋 {service['usado_para']}")
        
        elif "passos" in section_data:
            for step in section_data["passos"]:
                print(f"\n  Passo {step['num']}: {step['titulo']}")
                print(f"  ⏱️  {step['tempo']}")
                print(f"  ▶️  {step['comando']}")
                print(f"  ✅ {step['resultado']}")
    
    # Footer
    print("\n" + "═"*80)
    print("\n💡 DICAS:")
    print("  • Comece por SUMMARY.md para visão geral")
    print("  • Execute 'python3 TESTS_SUMMARY.py' para dashboard visual")
    print("  • Siga fluxo de trabalho recomendado na ordem")
    print("  • Consulte TESTE_REDIS_GUIDE.md para troubleshooting")
    print("  • Tudo pronto em 3 passos: setup → diagnose → test")
    
    print("\n🚀 COMECE AGORA:")
    print("  1. python3 setup_upstash.py")
    print("  2. python3 diagnose.py")
    print("  3. python3 test_redis_integration.py")
    print("\n" + "═"*80 + "\n")

def print_quick_commands():
    """Imprime comandos rápidos"""
    
    print("\n" + "═"*80)
    print("⚡ COMANDOS RÁPIDOS".center(80))
    print("═"*80 + "\n")
    
    commands = {
        "Setup": "python3 setup_upstash.py",
        "Diagnose": "python3 diagnose.py",
        "Tests": "python3 test_redis_integration.py",
        "Monitor": "python3 monitor_logs.py",
        "Dashboard": "python3 TESTS_SUMMARY.py",
        "Docs": "cat TESTE_REDIS_GUIDE.md",
        "App (dev)": "python3 -m uvicorn src.main:app --reload",
        "App (prod)": "python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000",
    }
    
    for name, cmd in commands.items():
        print(f"  {name:<15} $ {cmd}")
    
    print("\n" + "═"*80 + "\n")

if __name__ == "__main__":
    import sys
    
    try:
        print_quick_commands()
        print_index()
        
        print("\n📖 Para ver conteúdo completo de um arquivo:")
        print("  $ cat <arquivo>")
        print("\n  Exemplos:")
        print("  $ cat SUMMARY.md")
        print("  $ cat TEST_README.md")
        print("  $ cat TESTE_REDIS_GUIDE.md")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrompido\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Erro: {e}\n")
        sys.exit(1)
