import asyncio
from typing import Any, Optional, Dict
from src.domain.interfaces.cache_service import ICacheService
from src.infrastructure.cache.memory_cache import InMemoryCache
from src.logger import get_logger

logger = get_logger("hybrid_cache")

class HybridCache(ICacheService):
    """
    Cache híbrido que usa memória local como L1 e Redis como L2
    Fallback automático para memória se Redis estiver indisponível
    """
    
    def __init__(self, redis_cache: Optional[ICacheService] = None, memory_cache: Optional[ICacheService] = None):
        self.redis_cache = redis_cache
        self.memory_cache = memory_cache or InMemoryCache()
        self._redis_available = True
        self._stats = {"l1_hits": 0, "l2_hits": 0, "misses": 0, "sets": 0, "redis_errors": 0}

    async def _try_redis_operation(self, operation):
        """Try Redis operation with fallback handling"""
        if not self.redis_cache or not self._redis_available:
            return None
            
        try:
            return await operation()
        except Exception as e:
            self._redis_available = False
            self._stats["redis_errors"] += 1
            logger.warning(f"Redis indisponível, usando apenas cache em memória: {e}")
            return None

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache (L1 -> L2 -> miss)"""
        # Try L1 cache first (memory)
        value = await self.memory_cache.get(key)
        if value is not None:
            self._stats["l1_hits"] += 1
            logger.debug(f"L1 HIT para chave: {key}")
            return value

        # Try L2 cache (Redis)
        if self.redis_cache and self._redis_available:
            redis_value = await self._try_redis_operation(
                lambda: self.redis_cache.get(key)
            )
            
            if redis_value is not None:
                # Store in L1 for faster subsequent access
                await self.memory_cache.set(key, redis_value, 300)  # 5 min in L1
                self._stats["l2_hits"] += 1
                logger.debug(f"L2 HIT para chave: {key} (copiado para L1)")
                return redis_value

        self._stats["misses"] += 1
        logger.debug(f"Cache MISS para chave: {key}")
        return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in both caches"""
        # Always set in L1 (memory)
        await self.memory_cache.set(key, value, min(ttl, 3600))  # Max 1h in memory
        
        # Try to set in L2 (Redis)
        if self.redis_cache:
            await self._try_redis_operation(
                lambda: self.redis_cache.set(key, value, ttl)
            )
        
        self._stats["sets"] += 1
        logger.debug(f"Cache SET para chave: {key} (TTL: {ttl}s)")

    async def delete(self, key: str) -> None:
        """Delete value from both caches"""
        await self.memory_cache.delete(key)
        
        if self.redis_cache:
            await self._try_redis_operation(
                lambda: self.redis_cache.delete(key)
            )

    async def clear(self) -> None:
        """Clear both caches"""
        await self.memory_cache.clear()
        
        if self.redis_cache:
            await self._try_redis_operation(
                lambda: self.redis_cache.clear()
            )

    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        memory_stats = await self.memory_cache.get_stats()
        
        redis_stats = {}
        if self.redis_cache:
            redis_stats = await self._try_redis_operation(
                lambda: self.redis_cache.get_stats()
            ) or {}

        total_hits = self._stats["l1_hits"] + self._stats["l2_hits"]
        total_requests = total_hits + self._stats["misses"]
        hit_ratio = (total_hits / total_requests * 100) if total_requests > 0 else 0

        return {
            "hybrid_stats": {
                "l1_hits": self._stats["l1_hits"],
                "l2_hits": self._stats["l2_hits"],
                "misses": self._stats["misses"],
                "sets": self._stats["sets"],
                "redis_errors": self._stats["redis_errors"],
                "hit_ratio": round(hit_ratio, 2),
                "redis_available": self._redis_available
            },
            "l1_cache": memory_stats,
            "l2_cache": redis_stats
        }

    async def health_check(self) -> Dict[str, Any]:
        """Check health of both cache layers"""
        memory_healthy = True
        try:
            await self.memory_cache.get("__health_check__")
        except Exception:
            memory_healthy = False

        redis_healthy = False
        if self.redis_cache:
            try:
                result = await self._try_redis_operation(
                    lambda: self.redis_cache.get("__health_check__")
                )
                redis_healthy = True
                self._redis_available = True
            except Exception:
                redis_healthy = False
                self._redis_available = False

        return {
            "memory_cache": memory_healthy,
            "redis_cache": redis_healthy,
            "overall_health": memory_healthy  # System works with just memory cache
        }

    async def cleanup_expired(self) -> Dict[str, int]:
        """Cleanup expired entries in both caches"""
        memory_cleaned = 0
        redis_cleaned = 0
        
        if hasattr(self.memory_cache, 'cleanup_expired'):
            memory_cleaned = await self.memory_cache.cleanup_expired()
        
        if self.redis_cache and hasattr(self.redis_cache, 'cleanup_expired'):
            redis_cleaned = await self._try_redis_operation(
                lambda: self.redis_cache.cleanup_expired()
            ) or 0

        return {
            "memory_cleaned": memory_cleaned,
            "redis_cleaned": redis_cleaned,
            "total_cleaned": memory_cleaned + redis_cleaned
        }