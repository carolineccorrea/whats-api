"""
Módulo de cache em memória para a WPP API.

Este módulo implementa as funcionalidades de cache em memória, integrado com o sistema de monitoramento via endpoints:
- /api/cache/health: Verifica a saúde do cache.
- /api/cache/stats: Exibe estatísticas do cache.

Atualizado em 12/10/2025 para refletir as melhorias implementadas com a integração do Redis e atualizações no Swagger.
"""

import time
import asyncio
import json
from typing import Dict, Any, Optional, Tuple
from src.domain.interfaces.cache_service import ICacheService
from src.logger import get_logger

logger = get_logger("memory_cache")

class InMemoryCache(ICacheService):
    def __init__(self):
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._lock = asyncio.Lock()
        self._stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0}

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self._lock:
            if key in self._cache:
                expires_at, value = self._cache[key]
                if expires_at > time.time():
                    self._stats["hits"] += 1
                    logger.debug(f"Cache HIT para chave: {key}")
                    return value
                else:
                    # Remove expired key
                    del self._cache[key]
                    logger.debug(f"Cache EXPIRED para chave: {key}")
            
            self._stats["misses"] += 1
            logger.debug(f"Cache MISS para chave: {key}")
            return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in cache with TTL"""
        expires_at = time.time() + ttl
        async with self._lock:
            self._cache[key] = (expires_at, value)
            self._stats["sets"] += 1
            logger.debug(f"Cache SET para chave: {key} (TTL: {ttl}s)")

    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        async with self._lock:
            if self._cache.pop(key, None):
                self._stats["deletes"] += 1
                logger.debug(f"Cache DELETE para chave: {key}")

    async def clear(self) -> None:
        """Clear all cache"""
        async with self._lock:
            cleared_count = len(self._cache)
            self._cache.clear()
            logger.info(f"Cache limpo: {cleared_count} itens removidos")

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        async with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_ratio = (self._stats["hits"] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "sets": self._stats["sets"],
                "deletes": self._stats["deletes"],
                "hit_ratio": round(hit_ratio, 2),
                "cache_size": len(self._cache),
                "total_requests": total_requests
            }

    async def cleanup_expired(self) -> int:
        """Remove expired entries from cache"""
        current_time = time.time()
        expired_keys = []
        
        async with self._lock:
            for key, (expires_at, _) in self._cache.items():
                if expires_at <= current_time:
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._cache[key]
        
        if expired_keys:
            logger.info(f"Limpeza automática: {len(expired_keys)} itens expirados removidos")
        
        return len(expired_keys)