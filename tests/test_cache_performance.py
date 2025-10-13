#!/usr/bin/env python3
"""
Script para testar o sistema de cache melhorado
"""

import asyncio
import sys
import time
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("test_cache")

async def test_cache_performance():
    """Test cache performance and functionality"""
    logger.info("="*60)
    logger.info("🧪 TESTE DE PERFORMANCE DO CACHE")
    logger.info("="*60)
    
    # Get cache service
    cache = get_cache_service()
    logger.info(f"Cache type: {cache.__class__.__name__}")
    
    # Test data
    test_data = {
        "chat_picture_123456": "base64_image_data_here_very_long_string" * 10,
        "chat_picture_789012": {"url": "https://example.com/image.jpg", "data": "base64_data"},
        "chat_picture_345678": None,
        "session_default": {"active": True, "last_seen": time.time()}
    }
    
    # Test SET operations
    logger.info("🔄 Testando operações SET...")
    start_time = time.time()
    
    for key, value in test_data.items():
        await cache.set(key, value, 3600)  # 1 hour TTL
    
    set_time = time.time() - start_time
    logger.info(f"✅ SET operations: {len(test_data)} itens em {set_time:.3f}s")
    
    # Test GET operations
    logger.info("🔍 Testando operações GET...")
    start_time = time.time()
    
    results = []
    for key in test_data.keys():
        result = await cache.get(key)
        results.append(result)
    
    get_time = time.time() - start_time
    logger.info(f"✅ GET operations: {len(test_data)} itens em {get_time:.3f}s")
    
    # Verify results
    hits = sum(1 for r in results if r is not None)
    logger.info(f"📊 Cache hits: {hits}/{len(test_data)}")
    
    # Test cache statistics
    logger.info("📈 Obtendo estatísticas do cache...")
    stats = await cache.get_stats()
    logger.info(f"Stats: {stats}")
    
    # Test cache health (if available)
    if hasattr(cache, 'health_check'):
        logger.info("🏥 Verificando saúde do cache...")
        health = await cache.health_check()
        logger.info(f"Health: {health}")
    
    # Test cleanup (if available)
    if hasattr(cache, 'cleanup_expired'):
        logger.info("🧹 Testando limpeza de itens expirados...")
        cleaned = await cache.cleanup_expired()
        logger.info(f"Itens limpos: {cleaned}")
    
    # Test DELETE operations
    logger.info("🗑️ Testando operações DELETE...")
    for key in list(test_data.keys())[:2]:  # Delete first 2 items
        await cache.delete(key)
    
    # Verify deletions
    remaining = 0
    for key in test_data.keys():
        result = await cache.get(key)
        if result is not None:
            remaining += 1
    
    logger.info(f"✅ Itens restantes após DELETE: {remaining}/{len(test_data)}")
    
    # Final stats
    final_stats = await cache.get_stats()
    logger.info(f"📊 Estatísticas finais: {final_stats}")
    
    logger.info("="*60)
    logger.info("✅ TESTE DE CACHE CONCLUÍDO")
    logger.info("="*60)

async def test_concurrent_access():
    """Test concurrent cache access"""
    logger.info("🚀 Testando acesso concorrente ao cache...")
    
    cache = get_cache_service()
    
    async def worker(worker_id: int, iterations: int):
        """Worker function for concurrent testing"""
        for i in range(iterations):
            key = f"worker_{worker_id}_item_{i}"
            value = f"data_from_worker_{worker_id}_iteration_{i}"
            
            # Set value
            await cache.set(key, value, 300)
            
            # Get value back
            retrieved = await cache.get(key)
            
            if retrieved != value:
                logger.error(f"❌ Worker {worker_id}: Value mismatch!")
                
    # Run multiple workers concurrently
    workers = 5
    iterations = 10
    
    start_time = time.time()
    tasks = [worker(i, iterations) for i in range(workers)]
    await asyncio.gather(*tasks)
    
    concurrent_time = time.time() - start_time
    total_ops = workers * iterations * 2  # SET + GET
    
    logger.info(f"✅ Acesso concorrente: {total_ops} operações em {concurrent_time:.3f}s")
    logger.info(f"📊 Taxa: {total_ops/concurrent_time:.1f} ops/sec")

async def main():
    """Main test function"""
    try:
        await test_cache_performance()
        await test_concurrent_access()
    except Exception as e:
        logger.error(f"❌ Erro no teste: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())