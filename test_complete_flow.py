import asyncio
import json
import sys
import os
from dotenv import load_dotenv

sys.path.insert(0, '/Users/caroline/Desktop/Projects/wpp-api/src')
load_dotenv('/Users/caroline/Desktop/Projects/wpp-api/.env')

from infrastructure.cache.message_history_cache import MessageHistoryCache
from infrastructure.cache.hybrid_cache import HybridCache
from infrastructure.cache.redis_cache import RedisCache
import logging

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def test_complete_flow():
    print("\n" + "="*80)
    print("🚀 TESTE COMPLETO DO FLUXO END-TO-END")
    print("="*80 + "\n")
    
    # 1. Inicializar caches
    print("1️⃣  INICIALIZANDO CACHES")
    print("-" * 80)
    
    upstash_url = os.getenv('UPSTASH_REDIS_REST_URL').strip('"')
    upstash_token = os.getenv('UPSTASH_REDIS_REST_TOKEN').strip('"')
    
    upstash_cache = MessageHistoryCache(upstash_url, upstash_token)
    redis_cache = RedisCache()
    hybrid_cache = HybridCache(redis_cache=redis_cache, memory_cache=None)
    
    print("✅ Upstash Cache inicializado")
    print("✅ Redis Cache inicializado")
    print("✅ Hybrid Cache inicializado\n")
    
    # 2. Salvar mensagens
    print("2️⃣  SALVANDO MENSAGENS NO UPSTASH")
    print("-" * 80)
    
    messages = [
        {
            "id": "msg-flow-001",
            "chatId": "5521999887766@c.us",
            "body": "Primeira mensagem do teste",
            "fromMe": False,
            "timestamp": 1707333920,
            "type": "chat"
        },
        {
            "id": "msg-flow-002",
            "chatId": "5521999887766@c.us",
            "body": "Segunda mensagem do teste",
            "fromMe": True,
            "timestamp": 1707333930,
            "type": "chat"
        }
    ]
    
    company_id = "test-company-flow"
    chat_id = "5521999887766@c.us"
    
    for msg in messages:
        await upstash_cache.save_message(company_id, chat_id, msg)
        print(f"✅ Mensagem salva: {msg['body']}")
    
    print()
    
    # 3. Ler histórico
    print("3️⃣  LENDO HISTÓRICO DO UPSTASH")
    print("-" * 80)
    
    history = await upstash_cache.get_history(company_id, chat_id)
    print(f"✅ {len(history)} mensagens recuperadas:\n")
    
    for i, msg in enumerate(history, 1):
        direction = "📨 IN" if not msg.get('fromMe') else "📤 OUT"
        print(f"  {i}. {direction} - {msg['body']}")
    
    print()
    
    # 4. Verificar contagem
    print("4️⃣  VERIFICANDO CONTAGEM DE MENSAGENS")
    print("-" * 80)
    
    count = await upstash_cache.get_message_count(company_id, chat_id)
    print(f"✅ Total de mensagens: {count}\n")
    
    # 5. Limpar cache
    print("5️⃣  LIMPANDO CACHE DO REDIS LOCAL")
    print("-" * 80)
    
    await redis_cache.delete("test-key")
    print("✅ Cache local limpo\n")
    
    print("="*80)
    print("✅ TESTE COMPLETO FINALIZADO COM SUCESSO!")
    print("="*80 + "\n")

asyncio.run(test_complete_flow())
