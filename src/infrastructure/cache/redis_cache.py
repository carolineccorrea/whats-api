import json
import time
from typing import Any, Optional, Dict
from src.domain.interfaces.cache_service import ICacheService
from src.logger import get_logger

logger = get_logger("redis_cache")

class RedisCache(ICacheService):
    def __init__(self, redis_url: str = "redis://localhost:6379", prefix: str = "wpp_api"):
        self.redis_url = redis_url
        self.prefix = prefix
        self.redis = None
        self._stats = {"hits": 0, "misses": 0, "sets": 0, "deletes": 0}

    async def _get_redis(self):
        """Get Redis connection, create if doesn't exist"""
        if self.redis is None:
            try:
                import redis.asyncio as redis
                
                # Parse Redis URL
                if self.redis_url.startswith("redis://"):
                    self.redis = redis.from_url(
                        self.redis_url,
                        encoding="utf-8",
                        decode_responses=True,
                        socket_timeout=5,
                        socket_connect_timeout=5,
                        retry_on_timeout=True
                    )
                else:
                    # Default connection
                    self.redis = redis.Redis(
                        host="localhost",
                        port=6379,
                        encoding="utf-8",
                        decode_responses=True,
                        socket_timeout=5,
                        socket_connect_timeout=5
                    )
                
                # Test connection
                await self.redis.ping()
                logger.info(f"Redis conectado em: {self.redis_url}")
            except Exception as e:
                logger.error(f"Erro ao conectar Redis: {e}")
                raise
        return self.redis

    def _make_key(self, key: str) -> str:
        """Create prefixed key"""
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            redis = await self._get_redis()
            prefixed_key = self._make_key(key)
            
            value = await redis.get(prefixed_key)
            if value is not None:
                self._stats["hits"] += 1
                logger.debug(f"Redis HIT para chave: {key}")
                return json.loads(value)
            else:
                self._stats["misses"] += 1
                logger.debug(f"Redis MISS para chave: {key}")
                return None
                
        except Exception as e:
            logger.error(f"Erro ao buscar no Redis (chave: {key}): {e}")
            self._stats["misses"] += 1
            return None

    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in cache with TTL"""
        try:
            redis = await self._get_redis()
            prefixed_key = self._make_key(key)
            
            serialized_value = json.dumps(value, ensure_ascii=False)
            await redis.setex(prefixed_key, ttl, serialized_value)
            
            self._stats["sets"] += 1
            logger.debug(f"Redis SET para chave: {key} (TTL: {ttl}s)")
            
        except Exception as e:
            logger.error(f"Erro ao salvar no Redis (chave: {key}): {e}")
            raise

    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        try:
            redis = await self._get_redis()
            prefixed_key = self._make_key(key)
            
            result = await redis.delete(prefixed_key)
            if result:
                self._stats["deletes"] += 1
                logger.debug(f"Redis DELETE para chave: {key}")
                
        except Exception as e:
            logger.error(f"Erro ao deletar do Redis (chave: {key}): {e}")

    async def clear(self) -> None:
        """Clear all cache with prefix"""
        try:
            redis = await self._get_redis()
            pattern = f"{self.prefix}:*"
            
            keys = await redis.keys(pattern)
            if keys:
                await redis.delete(*keys)
                logger.info(f"Redis limpo: {len(keys)} itens removidos")
            else:
                logger.info("Redis já estava limpo")
                
        except Exception as e:
            logger.error(f"Erro ao limpar Redis: {e}")

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        try:
            redis = await self._get_redis()
            info = await redis.info()
            
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_ratio = (self._stats["hits"] / total_requests * 100) if total_requests > 0 else 0
            
            return {
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "sets": self._stats["sets"],
                "deletes": self._stats["deletes"],
                "hit_ratio": round(hit_ratio, 2),
                "total_requests": total_requests,
                "redis_info": {
                    "connected_clients": info.get("connected_clients", 0),
                    "used_memory_human": info.get("used_memory_human", "N/A"),
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0),
                }
            }
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas do Redis: {e}")
            return self._stats

    async def close(self):
        """Close Redis connection"""
        if self.redis:
            await self.redis.close()
            logger.info("Conexão Redis fechada")