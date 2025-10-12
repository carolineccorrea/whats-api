import time
import asyncio
from typing import Dict, Any, Optional, Tuple

from src.domain.interfaces.cache_service import ICacheService

class InMemoryCache(ICacheService):
    def __init__(self):
        self._cache: Dict[str, Tuple[float, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[Tuple[float, Any]]:
        """Get value from cache"""
        async with self._lock:
            if key in self._cache:
                expires_at, value = self._cache[key]
                if expires_at > time.time():
                    return expires_at, value
                del self._cache[key]
            return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in cache with TTL"""
        expires_at = time.time() + ttl
        async with self._lock:
            self._cache[key] = (expires_at, value)

    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        async with self._lock:
            self._cache.pop(key, None)