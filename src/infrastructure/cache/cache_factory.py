import os
from typing import Optional
from src.domain.interfaces.cache_service import ICacheService
from src.infrastructure.cache.memory_cache import InMemoryCache
from src.infrastructure.cache.hybrid_cache import HybridCache
from src.logger import get_logger

logger = get_logger("cache_factory")

class CacheFactory:
    """Factory para criar diferentes tipos de cache baseado na configuração"""
    
    _instance: Optional[ICacheService] = None
    
    @classmethod
    def create_cache(cls, cache_type: str = "auto") -> ICacheService:
        """
        Cria instância de cache baseada no tipo especificado
        
        Args:
            cache_type: "memory", "redis", "hybrid", "auto"
        """
        
        if cls._instance is not None:
            return cls._instance
            
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        
        if cache_type == "auto":
            # Auto-detect best cache type
            cache_type = cls._detect_best_cache_type(redis_url)
        
        logger.info(f"Inicializando cache tipo: {cache_type}")
        
        if cache_type == "memory":
            cls._instance = InMemoryCache()
            logger.info("Cache em memória inicializado")
            
        elif cache_type == "redis":
            try:
                from src.infrastructure.cache.redis_cache import RedisCache
                cls._instance = RedisCache(redis_url)
                logger.info(f"Cache Redis inicializado: {redis_url}")
            except ImportError:
                logger.warning("aioredis não disponível, usando cache em memória")
                cls._instance = InMemoryCache()
                
        elif cache_type == "hybrid":
            try:
                from src.infrastructure.cache.redis_cache import RedisCache
                redis_cache = RedisCache(redis_url)
                memory_cache = InMemoryCache()
                cls._instance = HybridCache(redis_cache, memory_cache)
                logger.info(f"Cache híbrido inicializado (Redis: {redis_url})")
            except ImportError:
                logger.warning("aioredis não disponível, usando apenas cache em memória")
                cls._instance = InMemoryCache()
        else:
            raise ValueError(f"Tipo de cache inválido: {cache_type}")
        
        return cls._instance
    
    @classmethod
    def _detect_best_cache_type(cls, redis_url: str) -> str:
        """Detecta o melhor tipo de cache baseado no ambiente"""
        
        # Check if Redis is available
        try:
            import aioredis
            # In production, prefer hybrid cache
            if os.getenv("ENVIRONMENT") == "production":
                return "hybrid"
            else:
                return "memory"  # Development - simpler setup
        except ImportError:
            return "memory"
    
    @classmethod
    def get_instance(cls) -> Optional[ICacheService]:
        """Retorna instância atual do cache"""
        return cls._instance
    
    @classmethod
    def reset(cls):
        """Reseta a instância (útil para testes)"""
        cls._instance = None


def get_cache_service() -> ICacheService:
    """
    Função helper para obter serviço de cache
    Usa variáveis de ambiente para configuração:
    - CACHE_TYPE: "memory", "redis", "hybrid", "auto" (default: "auto")
    - REDIS_URL: URL do Redis (default: "redis://localhost:6379")
    """
    cache_type = os.getenv("CACHE_TYPE", "auto")
    return CacheFactory.create_cache(cache_type)