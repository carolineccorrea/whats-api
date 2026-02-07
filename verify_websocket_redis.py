#!/usr/bin/env python3
"""
🔍 Script de Diagnóstico: Verificar Integração WebSocket + Redis

Valida:
1. Configuração do Upstash Redis
2. Singleton get_message_history_cache()
3. Fluxo completo: Webhook → Redis → WebSocket
4. Logs de cada etapa
"""

import asyncio
import json
from pathlib import Path
from typing import Optional, Dict, Any


def print_header(title: str):
    """Imprime cabeçalho formatado"""
    print("\n" + "="*80)
    print(f"🔍 {title}")
    print("="*80)


def print_section(title: str):
    """Imprime seção"""
    print(f"\n📋 {title}")
    print("-" * 80)


def check_environment_variables():
    """Verifica variáveis de ambiente necessárias"""
    print_header("1. VERIFICAÇÃO DE VARIÁVEIS DE AMBIENTE")
    
    import os
    from dotenv import load_dotenv
    
    # Carregar .env
    env_file = Path(".") / "waha.env"
    if env_file.exists():
        load_dotenv(env_file)
        print(f"✅ Arquivo encontrado: {env_file}")
    else:
        print(f"❌ Arquivo não encontrado: {env_file}")
        return False
    
    # Verificar variáveis críticas
    required_vars = {
        "UPSTASH_REDIS_REST_URL": "URL do Upstash Redis REST API",
        "UPSTASH_REDIS_REST_TOKEN": "Token de autenticação Upstash",
    }
    
    all_ok = True
    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            # Mostrar apenas primeiros caracteres do token
            display_value = value[:20] + "..." if len(value) > 20 else value
            print(f"✅ {var}: {display_value}")
        else:
            print(f"❌ {var}: NÃO CONFIGURADO")
            all_ok = False
    
    return all_ok


async def check_message_cache_singleton():
    """Verifica se o singleton get_message_history_cache() funciona"""
    print_header("2. VERIFICAÇÃO DO SINGLETON MessageHistoryCache")
    
    try:
        from src.infrastructure.cache.message_history_cache import get_message_history_cache
        
        cache = get_message_history_cache()
        
        if cache is None:
            print("❌ get_message_history_cache() retornou None")
            print("   → Upstash provavelmente não configurado")
            return False
        
        print(f"✅ Singleton criado: {type(cache).__name__}")
        print(f"✅ Inicializado: {cache._initialized}")
        print(f"✅ Redis disponível: {cache._redis is not None}")
        
        return True
    
    except Exception as e:
        print(f"❌ Erro ao criar singleton: {e}")
        return False


async def check_webhook_handler():
    """Verifica se WebhookEventHandler está configurado corretamente"""
    print_header("3. VERIFICAÇÃO DO WebhookEventHandler")
    
    try:
        from src.presentation.controllers.webhook_controller import webhook_handler
        
        print(f"✅ Webhook handler importado: {type(webhook_handler).__name__}")
        print(f"✅ Message service: {webhook_handler.message_service is not None}")
        print(f"✅ WebSocket manager: {webhook_handler.websocket_manager is not None}")
        print(f"✅ Message cache: {webhook_handler.message_cache is not None}")
        
        if webhook_handler.message_cache is None:
            print("⚠️ AVISO: message_cache é None - Redis save será skipped!")
            return False
        
        return True
    
    except Exception as e:
        print(f"❌ Erro ao verificar webhook handler: {e}")
        return False


async def check_websocket_manager():
    """Verifica se WebSocketManager está funcionando"""
    print_header("4. VERIFICAÇÃO DO WebSocketManager")
    
    try:
        from src.infrastructure.websocket.websocket_manager import manager
        
        print(f"✅ WebSocket manager importado")
        print(f"✅ Conexões ativas: {manager.get_connection_count()}")
        
        stats = manager.get_stats()
        print(f"✅ Stats disponíveis:")
        for key, value in stats.items():
            if not key.startswith("connection"):
                print(f"   - {key}: {value}")
        
        return True
    
    except Exception as e:
        print(f"❌ Erro ao verificar WebSocket manager: {e}")
        return False


async def simulate_webhook_event():
    """Simula um evento de webhook para testar fluxo completo"""
    print_header("5. SIMULAÇÃO DE EVENTO WEBHOOK")
    
    try:
        from src.presentation.controllers.webhook_controller import webhook_handler
        from datetime import datetime
        
        # Criar evento de teste
        test_event = {
            "event": "message",
            "session": "default",
            "company_id": "test-company",
            "payload": {
                "id": "test_msg_001",
                "chatId": "5521999999999@c.us",
                "from": "5521999999999@c.us",
                "body": "🧪 Mensagem de teste para verificar Redis + WebSocket",
                "fromMe": False,
                "timestamp": int(datetime.now().timestamp()),
                "hasMedia": False,
                "type": "chat"
            }
        }
        
        print(f"\n📤 Simulando evento:")
        print(json.dumps(test_event, indent=2, ensure_ascii=False))
        
        # Chamar handler
        print(f"\n⏳ Processando evento...")
        result = await webhook_handler.handle_event(test_event)
        
        print(f"\n✅ Resultado:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        return result.get("status") == "ok"
    
    except Exception as e:
        print(f"❌ Erro ao simular evento: {e}")
        import traceback
        traceback.print_exc()
        return False


async def check_redis_data():
    """Verifica se dados foram salvos no Redis"""
    print_header("6. VERIFICAÇÃO DE DADOS NO REDIS")
    
    try:
        from src.infrastructure.cache.message_history_cache import get_message_history_cache
        
        cache = get_message_history_cache()
        if not cache or not cache._initialized:
            print("⚠️ Cache não inicializado")
            return False
        
        # Tentar buscar dados salvos
        history = await cache.get_history(
            company_id="test-company",
            chat_id="5521999999999@c.us",
            limit=10
        )
        
        if history:
            print(f"✅ Encontrado histórico com {len(history)} mensagens:")
            for i, msg in enumerate(history[-3:]):  # Mostrar últimas 3
                print(f"\n   Mensagem {i+1}:")
                print(f"   - ID: {msg.get('id')}")
                print(f"   - Body: {msg.get('body', '')[:50]}")
                print(f"   - Timestamp: {msg.get('timestamp')}")
        else:
            print("❌ Nenhuma mensagem encontrada no Redis")
            print("   → Verifique se save_message() retornou True")
        
        return history is not None
    
    except Exception as e:
        print(f"❌ Erro ao verificar dados Redis: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Executa todas as verificações"""
    print("\n")
    print("╔" + "═"*78 + "╗")
    print("║" + "🔍 DIAGNÓSTICO COMPLETO: WebSocket + Redis Integration".center(78) + "║")
    print("╚" + "═"*78 + "╝")
    
    results = {}
    
    # 1. Verificar variáveis de ambiente
    results["Environment Variables"] = check_environment_variables()
    
    # 2. Verificar singleton
    results["MessageHistoryCache Singleton"] = await check_message_cache_singleton()
    
    # 3. Verificar webhook handler
    results["WebhookEventHandler"] = await check_webhook_handler()
    
    # 4. Verificar WebSocket manager
    results["WebSocketManager"] = await check_websocket_manager()
    
    # 5. Simular evento (só se tudo anterior passou)
    if all(results.values()):
        print_section("SIMULANDO EVENTO...")
        results["Event Simulation"] = await simulate_webhook_event()
        
        # 6. Verificar dados no Redis
        print_section("AGUARDANDO 1 SEGUNDO...")
        await asyncio.sleep(1)
        results["Redis Data"] = await check_redis_data()
    else:
        print_section("⚠️ SIMULAÇÃO PULADA")
        print("Pré-requisitos não atendidos. Corrija os erros acima.")
    
    # Resumo final
    print_header("📊 RESUMO FINAL")
    
    print("\n✅ PASSOU:")
    for check, passed in results.items():
        if passed:
            print(f"   ✓ {check}")
    
    print("\n❌ FALHOU:")
    for check, passed in results.items():
        if not passed:
            print(f"   ✗ {check}")
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    print(f"\n📈 Resultado: {passed}/{total} verificações passaram")
    
    if passed == total:
        print("\n✅ INTEGRAÇÃO OK! WebSocket + Redis funcionando corretamente.")
    else:
        print("\n❌ PROBLEMAS ENCONTRADOS. Verifique os logs acima.")
    
    print("\n" + "="*80 + "\n")
    
    return passed == total


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⏹️ Interrompido pelo usuário")
        exit(1)
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
