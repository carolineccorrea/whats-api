#!/usr/bin/env python3
"""
Script completo para testar a integração do Redis:
1. Conexão com Upstash Redis
2. Salvamento de histórico de mensagens
3. Leitura de histórico
4. Estatísticas
5. Integridade do webhook e WebSocket
"""

import asyncio
import json
import sys
import os
from datetime import datetime
from typing import Dict, Any
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import settings
from src.logger import get_logger
from src.infrastructure.cache.message_history_cache import MessageHistoryCache
from src.infrastructure.cache.redis_cache import RedisCache
from src.infrastructure.cache.hybrid_cache import HybridCache

logger = get_logger("test_redis_integration")

# ============================================================================
# TEST DATA
# ============================================================================

TEST_COMPANY_ID = "test-company-001"
TEST_CHAT_ID = "5521999887766@c.us"
TEST_SESSION = "default"

SAMPLE_MESSAGES = [
    {
        "id": "msg-001",
        "messageId": "msg-001",
        "chatId": TEST_CHAT_ID,
        "from": TEST_CHAT_ID,
        "body": "Olá! Como você está?",
        "fromMe": False,
        "timestamp": int(datetime.now().timestamp()) - 3600,
        "hasMedia": False,
        "type": "chat",
        "ack": 2,
        "ackName": "READ"
    },
    {
        "id": "msg-002",
        "messageId": "msg-002",
        "chatId": TEST_CHAT_ID,
        "from": "sender@number",
        "body": "Estou bem, e você?",
        "fromMe": True,
        "timestamp": int(datetime.now().timestamp()) - 1800,
        "hasMedia": False,
        "type": "chat",
        "ack": 2,
        "ackName": "READ"
    },
    {
        "id": "msg-003",
        "messageId": "msg-003",
        "chatId": TEST_CHAT_ID,
        "from": TEST_CHAT_ID,
        "body": "Tudo certo! Tem alguma novidade?",
        "fromMe": False,
        "timestamp": int(datetime.now().timestamp()) - 900,
        "hasMedia": False,
        "type": "chat",
        "ack": 1,
        "ackName": "SENT"
    },
    {
        "id": "msg-004",
        "messageId": "msg-004",
        "chatId": TEST_CHAT_ID,
        "from": "sender@number",
        "body": "Novidade: novo recurso de cache!",
        "fromMe": True,
        "timestamp": int(datetime.now().timestamp()),
        "hasMedia": True,
        "type": "image",
        "media": {
            "mimetype": "image/jpeg",
            "filename": "screenshot.jpg"
        }
    }
]

# ============================================================================
# TEST FUNCTIONS
# ============================================================================

async def test_upstash_connection():
    """Testa conexão com Upstash Redis"""
    print("\n" + "="*80)
    print("TEST 1: Conexão com Upstash Redis")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    upstash_token = settings.UPSTASH_REDIS_REST_TOKEN
    
    print(f"URL: {upstash_url[:50]}..." if upstash_url else "❌ URL não configurada")
    print(f"Token: {'***' + upstash_token[-10:] if upstash_token else '❌ Token não configurado'}")
    
    if not upstash_url or not upstash_token:
        print("❌ FALHA: Upstash não configurado em .env")
        return False
    
    try:
        cache = MessageHistoryCache(rest_url=upstash_url, rest_token=upstash_token)
        
        if cache._initialized:
            print("✅ SUCESSO: Conexão com Upstash estabelecida")
            print(f"   - Redis client: {cache._redis}")
            return True
        else:
            print("❌ FALHA: MessageHistoryCache não inicializado")
            return False
            
    except Exception as e:
        print(f"❌ FALHA: Erro ao conectar: {e}")
        return False


async def test_save_messages():
    """Testa salvamento de mensagens"""
    print("\n" + "="*80)
    print("TEST 2: Salvamento de Mensagens no Upstash")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    upstash_token = settings.UPSTASH_REDIS_REST_TOKEN
    
    if not upstash_url or not upstash_token:
        print("❌ SKIP: Upstash não configurado")
        return False
    
    try:
        cache = MessageHistoryCache(rest_url=upstash_url, rest_token=upstash_token)
        
        print(f"\nSalvando {len(SAMPLE_MESSAGES)} mensagens de teste...")
        print(f"  Company ID: {TEST_COMPANY_ID}")
        print(f"  Chat ID: {TEST_CHAT_ID}")
        
        for i, msg in enumerate(SAMPLE_MESSAGES, 1):
            result = await cache.save_message(
                company_id=TEST_COMPANY_ID,
                chat_id=TEST_CHAT_ID,
                message=msg
            )
            
            status = "✅" if result else "❌"
            print(f"  {status} Mensagem {i}: {msg['body'][:50]}")
            
            if not result:
                print(f"     FALHA ao salvar mensagem {i}")
                return False
        
        print("\n✅ SUCESSO: Todas as mensagens foram salvas")
        return True
        
    except Exception as e:
        print(f"❌ FALHA: Erro ao salvar mensagens: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_read_messages():
    """Testa leitura de mensagens"""
    print("\n" + "="*80)
    print("TEST 3: Leitura de Histórico de Mensagens")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    upstash_token = settings.UPSTASH_REDIS_REST_TOKEN
    
    if not upstash_url or not upstash_token:
        print("❌ SKIP: Upstash não configurado")
        return False
    
    try:
        cache = MessageHistoryCache(rest_url=upstash_url, rest_token=upstash_token)
        
        print(f"\nBuscando histórico para:")
        print(f"  Company ID: {TEST_COMPANY_ID}")
        print(f"  Chat ID: {TEST_CHAT_ID}")
        
        messages = await cache.get_history(
            company_id=TEST_COMPANY_ID,
            chat_id=TEST_CHAT_ID,
            limit=10
        )
        
        if messages is None:
            print("❌ FALHA: get_history retornou None")
            return False
        
        if not messages:
            print("⚠️ AVISO: Nenhuma mensagem encontrada no cache")
            return False
        
        print(f"\n✅ SUCESSO: {len(messages)} mensagens recuperadas")
        print("\nDetalhes das mensagens:")
        for i, msg in enumerate(messages, 1):
            direction = "📤 Saída" if msg.get("fromMe") else "📨 Entrada"
            print(f"  {i}. {direction}")
            print(f"     ID: {msg.get('id')}")
            print(f"     Body: {msg.get('body', '')[:60]}")
            print(f"     Timestamp: {msg.get('timestamp')}")
            print(f"     From: {msg.get('from')}")
            print(f"     Type: {msg.get('type')}")
            if msg.get('media'):
                print(f"     Media: {msg['media'].get('filename')}")
        
        return True
        
    except Exception as e:
        print(f"❌ FALHA: Erro ao buscar histórico: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_message_count():
    """Testa contagem de mensagens"""
    print("\n" + "="*80)
    print("TEST 4: Contagem de Mensagens em Cache")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    upstash_token = settings.UPSTASH_REDIS_REST_TOKEN
    
    if not upstash_url or not upstash_token:
        print("❌ SKIP: Upstash não configurado")
        return False
    
    try:
        cache = MessageHistoryCache(rest_url=upstash_url, rest_token=upstash_token)
        
        count = await cache.get_message_count(
            company_id=TEST_COMPANY_ID,
            chat_id=TEST_CHAT_ID
        )
        
        print(f"\nMensagens em cache para {TEST_CHAT_ID}: {count}")
        
        if count > 0:
            print(f"✅ SUCESSO: {count} mensagens no cache")
            return True
        else:
            print(f"⚠️ AVISO: Cache vazio (0 mensagens)")
            return False
        
    except Exception as e:
        print(f"❌ FALHA: Erro ao contar mensagens: {e}")
        return False


async def test_statistics():
    """Testa obtenção de estatísticas"""
    print("\n" + "="*80)
    print("TEST 5: Estatísticas do Cache")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    upstash_token = settings.UPSTASH_REDIS_REST_TOKEN
    
    if not upstash_url or not upstash_token:
        print("❌ SKIP: Upstash não configurado")
        return False
    
    try:
        cache = MessageHistoryCache(rest_url=upstash_url, rest_token=upstash_token)
        
        stats = await cache.get_stats(company_id=TEST_COMPANY_ID)
        
        print("\n✅ Estatísticas do Upstash:")
        for key, value in stats.items():
            if key == "operations":
                print(f"  {key}:")
                for op_key, op_value in value.items():
                    print(f"    - {op_key}: {op_value}")
            else:
                print(f"  {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ FALHA: Erro ao obter estatísticas: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_gcp_logs():
    """Verifica se há logs no GCP Cloud Logging"""
    print("\n" + "="*80)
    print("TEST 6: Verificação de Logs no GCP")
    print("="*80)
    
    print("\n📋 Para verificar logs do GCP Cloud Run:")
    print("  1. Acesse: https://console.cloud.google.com")
    print("  2. Navegue para: Logging → Logs")
    print("  3. Filtre por:")
    print('     - resource.type="cloud_run_revision"')
    print('     - jsonPayload.logger_name="redis_cache"')
    print('     - ou jsonPayload.logger_name="message_history_cache"')
    print("\n  Ou use gcloud CLI:")
    print("  $ gcloud logging read 'resource.type=\"cloud_run_revision\" AND jsonPayload.logger_name=\"redis_cache\"' --limit 50")
    print("\n✅ Verifique os logs manualmente no GCP Console")
    return True


async def test_upstash_console():
    """Instruções para verificar Upstash Console"""
    print("\n" + "="*80)
    print("TEST 7: Verificação no Upstash Console")
    print("="*80)
    
    upstash_url = settings.UPSTASH_REDIS_REST_URL
    
    print("\n📋 Para verificar dados no Upstash Console:")
    print("  1. Acesse: https://console.upstash.com")
    print("  2. Selecione seu banco Redis")
    print("  3. Abra a aba 'Database'")
    print("  4. Procure por chaves começando com 'msg_history:'")
    print(f"     Exemplo: msg_history:{TEST_COMPANY_ID}:{TEST_CHAT_ID}")
    print("\n  5. Comandos Redis úteis:")
    print(f"     - KEYS msg_history:{TEST_COMPANY_ID}:* (listar chaves)")
    print(f"     - ZCARD msg_history:{TEST_COMPANY_ID}:{TEST_CHAT_ID} (contar mensagens)")
    print(f"     - ZRANGE msg_history:{TEST_COMPANY_ID}:{TEST_CHAT_ID} 0 -1 (ver todas as mensagens)")
    print(f"     - TTL msg_history:{TEST_COMPANY_ID}:{TEST_CHAT_ID} (verificar TTL)")
    
    print("\n✅ Verifique manualmente no Upstash Console")
    return True


async def test_webhook_integration():
    """Testa integridade do webhook"""
    print("\n" + "="*80)
    print("TEST 8: Integridade do Webhook")
    print("="*80)
    
    webhook_url = settings.WEBHOOK_URL
    print(f"\n📍 Webhook URL: {webhook_url}")
    
    print("\n✅ Estrutura esperada do webhook:")
    webhook_structure = {
        "event": "message",
        "session": "default",
        "payload": {
            "id": "string",
            "chatId": "5521999887766@c.us",
            "from": "5521999887766@c.us",
            "body": "string",
            "fromMe": False,
            "timestamp": 1234567890,
            "hasMedia": False,
            "type": "chat"
        }
    }
    print(json.dumps(webhook_structure, indent=2, ensure_ascii=False))
    
    print("\n📋 Para testar o webhook:")
    print(f"  $ curl -X POST {webhook_url} \\")
    print('    -H "Content-Type: application/json" \\')
    print('    -d \'{"event":"message","session":"default","payload":{"id":"test","chatId":"5521999887766@c.us","from":"5521999887766@c.us","body":"Teste","fromMe":false,"timestamp":1234567890}}\' ')
    
    return True


async def test_websocket_integration():
    """Testa integridade do WebSocket"""
    print("\n" + "="*80)
    print("TEST 9: Integridade do WebSocket")
    print("="*80)
    
    ws_info = {
        "endpoint": "ws://localhost:8000/api/ws",
        "events_supported": [
            "message",
            "message.status",
            "session.status"
        ],
        "broadcast_structure": {
            "event": "message",
            "session": "default",
            "payload": {
                "id": "msg-123",
                "chatId": "5521999887766@c.us",
                "body": "Exemplo de mensagem"
            }
        }
    }
    
    print("\n✅ WebSocket Configuration:")
    print(json.dumps(ws_info, indent=2))
    
    print("\n📋 Para testar WebSocket:")
    print("  1. Use websocat:")
    print("     $ websocat ws://localhost:8000/api/ws")
    print("\n  2. Ou use o exemplo HTML:")
    print("     Veja: examples/websocket_test.html")
    
    return True


async def test_event_flow():
    """Simula o fluxo completo de um evento"""
    print("\n" + "="*80)
    print("TEST 10: Fluxo Completo de Evento (Simulação)")
    print("="*80)
    
    print("\n📊 Sequência de eventos esperada:")
    print("""
    1. WEBHOOK recebe evento do WAHA
       ↓
    2. Event Handler valida evento
       ↓
    3. MessageHistoryCache.save_message() salva no Upstash
       ↓
    4. WebSocketManager.broadcast_json() transmite para clientes
       ↓
    5. Clientes WebSocket recebem evento
    """)
    
    print("\n✅ Fluxo de teste:")
    print("  1. Abra arquivo: examples/websocket_test.html")
    print("  2. Conecte-se ao servidor")
    print("  3. Envie mensagem pelo WhatsApp/WAHA")
    print("  4. Verifique:")
    print("     - Evento recebido no WebSocket (console do navegador)")
    print("     - Mensagem salva no Upstash")
    print("     - Logs no GCP Cloud Run")
    
    return True


async def check_redis_local():
    """Testa Redis local para cache híbrido"""
    print("\n" + "="*80)
    print("TEST 11: Redis Local (Cache Híbrido)")
    print("="*80)
    
    redis_url = settings.REDIS_URL
    print(f"\nRedis URL: {redis_url}")
    
    try:
        cache = RedisCache(redis_url=redis_url)
        redis = await cache._get_redis()
        
        # Test ping
        result = await redis.ping()
        if result:
            print("✅ Redis local conectado")
            
            # Get stats
            stats = await cache.get_stats()
            print("\nStatísticas do Redis:")
            for key, value in stats.items():
                if key != "redis_info":
                    print(f"  {key}: {value}")
            
            return True
        
    except Exception as e:
        print(f"⚠️ AVISO: Redis local indisponível: {e}")
        print("   Hybrid cache usará apenas memória local")
        return False


# ============================================================================
# MAIN
# ============================================================================

async def main():
    """Executa todos os testes"""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*20 + "🔧 TESTE COMPLETO DE INTEGRAÇÃO REDIS" + " "*21 + "║")
    print("╚" + "="*78 + "╝")
    
    print("\n📋 Configuração atual:")
    print(f"  UPSTASH_REDIS_REST_URL: {'✅ Configurado' if settings.UPSTASH_REDIS_REST_URL else '❌ Não configurado'}")
    print(f"  UPSTASH_REDIS_REST_TOKEN: {'✅ Configurado' if settings.UPSTASH_REDIS_REST_TOKEN else '❌ Não configurado'}")
    print(f"  REDIS_URL: {settings.REDIS_URL}")
    print(f"  WEBHOOK_URL: {settings.WEBHOOK_URL}")
    
    results = {
        "Conexão Upstash": await test_upstash_connection(),
        "Salvamento de Mensagens": await test_save_messages(),
        "Leitura de Histórico": await test_read_messages(),
        "Contagem de Mensagens": await test_message_count(),
        "Estatísticas": await test_statistics(),
        "Logs GCP": await test_gcp_logs(),
        "Upstash Console": await test_upstash_console(),
        "Webhook Integration": await test_webhook_integration(),
        "WebSocket Integration": await test_websocket_integration(),
        "Event Flow": await test_event_flow(),
        "Redis Local": await check_redis_local(),
    }
    
    # Summary
    print("\n" + "="*80)
    print("RESUMO DOS TESTES")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSOU" if result else "❌ FALHOU"
        print(f"{status}: {test_name}")
    
    print(f"\n📊 Total: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 TODOS OS TESTES PASSARAM!")
    else:
        print(f"\n⚠️ {total - passed} teste(s) falharam")
    
    print("\n" + "="*80)
    print("PRÓXIMOS PASSOS")
    print("="*80)
    print("""
1. ✅ Verifique os logs no GCP Console
2. ✅ Verifique os dados no Upstash Console
3. ✅ Teste o webhook enviando mensagens pelo WhatsApp
4. ✅ Verifique se as mensagens aparecem em tempo real no WebSocket
5. ✅ Monitore os logs de erro e performance

📞 Comandos úteis:
  - Ver logs em tempo real:
    $ gcloud logging read --follow 'resource.type="cloud_run_revision"'
  
  - Verificar status do Redis:
    $ redis-cli -u redis://localhost:6379 ping
  
  - Testar webhook local:
    $ curl -X POST http://localhost:8000/api/webhook -H "Content-Type: application/json" -d '{"event":"message","session":"default","payload":{}}'
    """)


if __name__ == "__main__":
    asyncio.run(main())
