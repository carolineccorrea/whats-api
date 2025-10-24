#!/usr/bin/env python3
"""
Script para testar o endpoint de fotos com cache melhorado
"""

import asyncio
import httpx
import time
import json
import pytest
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

@pytest.mark.skip(reason="Teste de integração que requer servidor rodando e pode ter timeout")
async def test_cache_endpoints():
    """Test all cache-related endpoints"""
    print("="*60)
    print("🧪 TESTANDO ENDPOINTS DE CACHE")
    print("="*60)
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        # Test cache health
        print("🏥 Testando saúde do cache...")
        response = await client.get(f"{BASE_URL}/api/cache/health")
        if response.status_code == 200:
            health = response.json()
            print(f"✅ Cache health: {health}")
        else:
            print(f"❌ Erro ao verificar saúde: {response.status_code}")
        
        # Test cache stats (initial)
        print("\n📊 Estatísticas iniciais do cache...")
        response = await client.get(f"{BASE_URL}/api/cache/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"Stats: {json.dumps(stats, indent=2)}")
        
        # Test pictures endpoint with cache
        print("\n📸 Testando endpoint de fotos (primeira chamada - sem cache)...")
        start_time = time.time()
        
        response = await client.get(f"{BASE_URL}/api/default/chats/pictures?concurrency=3")
        
        first_call_time = time.time() - start_time
        
        if response.status_code == 200:
            pictures = response.json()
            print(f"✅ Primeira chamada: {len(pictures)} fotos em {first_call_time:.2f}s")
        else:
            print(f"❌ Erro na primeira chamada: {response.status_code}")
            return
        
        # Test cache stats (after first call)
        print("\n📊 Estatísticas após primeira chamada...")
        response = await client.get(f"{BASE_URL}/api/cache/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"Stats: {json.dumps(stats, indent=2)}")
        
        # Test pictures endpoint again (should use cache)
        print("\n📸 Testando endpoint de fotos (segunda chamada - com cache)...")
        start_time = time.time()
        
        response = await client.get(f"{BASE_URL}/api/default/chats/pictures?concurrency=3")
        
        second_call_time = time.time() - start_time
        
        if response.status_code == 200:
            cached_pictures = response.json()
            print(f"✅ Segunda chamada: {len(cached_pictures)} fotos em {second_call_time:.2f}s")
            
            # Calculate speedup
            if first_call_time > 0:
                speedup = first_call_time / second_call_time
                print(f"🚀 Speedup com cache: {speedup:.1f}x mais rápido")
            
        else:
            print(f"❌ Erro na segunda chamada: {response.status_code}")
        
        # Test cache stats (after second call)
        print("\n📊 Estatísticas após segunda chamada...")
        response = await client.get(f"{BASE_URL}/api/cache/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"Stats: {json.dumps(stats, indent=2)}")
        
        # Test cleanup
        print("\n🧹 Testando limpeza de cache...")
        response = await client.post(f"{BASE_URL}/api/cache/cleanup")
        if response.status_code == 200:
            cleanup_result = response.json()
            print(f"✅ Limpeza: {cleanup_result}")
        
        # Test clear cache
        print("\n🗑️ Limpando todo o cache...")
        response = await client.post(f"{BASE_URL}/api/cache/clear")
        if response.status_code == 200:
            clear_result = response.json()
            print(f"✅ Cache limpo: {clear_result}")
        
        # Test cache stats (after clear)
        print("\n📊 Estatísticas após limpeza...")
        response = await client.get(f"{BASE_URL}/api/cache/stats")
        if response.status_code == 200:
            stats = response.json()
            print(f"Stats: {json.dumps(stats, indent=2)}")

@pytest.mark.skip(reason="Teste de integração que requer servidor rodando em localhost:8000")
async def test_individual_cache_operations():
    """Test individual cache key operations"""
    print("\n" + "="*60)
    print("🔑 TESTANDO OPERAÇÕES DE CHAVES INDIVIDUAIS")
    print("="*60)
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        
        test_key = "test_cache_key"
        
        # Test getting non-existent key
        print(f"🔍 Buscando chave inexistente: {test_key}")
        response = await client.get(f"{BASE_URL}/api/cache/{test_key}")
        if response.status_code == 200:
            result = response.json()
            print(f"Resultado: {result}")
        
        # The cache system doesn't have a direct SET endpoint via API
        # But we can test DELETE on non-existent key
        print(f"\n🗑️ Deletando chave inexistente: {test_key}")
        response = await client.delete(f"{BASE_URL}/api/cache/{test_key}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Delete result: {result}")

async def performance_test():
    """Test cache performance with multiple concurrent requests"""
    print("\n" + "="*60)
    print("⚡ TESTE DE PERFORMANCE COM CONCORRÊNCIA")
    print("="*60)
    
    async def make_request(client, request_id):
        """Make a single request"""
        start = time.time()
        response = await client.get(f"{BASE_URL}/api/default/chats/pictures?concurrency=2")
        duration = time.time() - start
        
        if response.status_code == 200:
            pictures = response.json()
            return {"id": request_id, "duration": duration, "count": len(pictures), "success": True}
        else:
            return {"id": request_id, "duration": duration, "error": response.status_code, "success": False}
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        
        # Clear cache first
        await client.post(f"{BASE_URL}/api/cache/clear")
        
        num_concurrent = 5
        
        print(f"🚀 Fazendo {num_concurrent} requisições simultâneas...")
        
        start_time = time.time()
        tasks = [make_request(client, i) for i in range(num_concurrent)]
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        print(f"\n📊 Resultados:")
        print(f"   Total time: {total_time:.2f}s")
        print(f"   Requests: {num_concurrent}")
        print(f"   Avg time per request: {total_time/num_concurrent:.2f}s")
        
        successful = [r for r in results if r.get("success")]
        if successful:
            avg_duration = sum(r["duration"] for r in successful) / len(successful)
            print(f"   Avg request duration: {avg_duration:.2f}s")
            print(f"   Success rate: {len(successful)}/{num_concurrent}")

async def main():
    """Main test function"""
    try:
        print("🚀 Iniciando testes de cache...")
        
        await test_cache_endpoints()
        await test_individual_cache_operations()
        await performance_test()
        
        print("\n" + "="*60)
        print("✅ TODOS OS TESTES CONCLUÍDOS")
        print("="*60)
        
    except Exception as e:
        print(f"❌ Erro durante os testes: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())