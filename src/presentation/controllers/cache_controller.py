from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("cache_controller")

router = APIRouter(tags=["⚡ Sistema de Cache"])


@router.get(
    "/api/cache/stats",
    summary="📊 Estatísticas do Cache",
    description="""
    Obtém estatísticas detalhadas de uso e performance do sistema de cache.

    ## 📈 **Informações Retornadas**
    - **Hits/Miss**: Taxa de acerto e falhas do cache
    - **Tamanho**: Número de itens armazenados
    - **Memória**: Uso de memória (quando aplicável)
    - **Tempo de Vida**: TTL médio dos itens
    - **Performance**: Métricas de velocidade

    ## 🎯 **Casos de Uso**
    - Monitoramento de performance
    - Otimização de recursos
    - Debugging de problemas de cache
    - Dashboards de sistema
    """,
    response_description="Estatísticas completas do sistema de cache",
)
async def get_cache_stats() -> Dict[str, Any]:
    """Get comprehensive cache statistics"""
    try:
        cache_service = get_cache_service()
        stats = await cache_service.get_stats()

        logger.info("Estatísticas de cache solicitadas")
        return {"status": "success", "stats": stats}
    except Exception as e:
        logger.error(f"Erro ao obter estatísticas do cache: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Erro interno do servidor",
                "message": "Não foi possível obter as estatísticas do cache.",
            },
        )


@router.post("/api/cache/clear")
async def clear_cache() -> Dict[str, str]:
    """Clear all cache entries"""
    try:
        cache_service = get_cache_service()
        await cache_service.clear()

        logger.info("Cache limpo via API")
        return {"status": "success", "message": "Cache cleared successfully"}
    except Exception as e:
        logger.error(f"Erro ao limpar cache: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Erro interno do servidor",
                "message": "Não foi possível limpar o cache.",
            },
        )


@router.get("/api/cache/health")
async def cache_health() -> Dict[str, Any]:
    """Check cache health status"""
    try:
        cache_service = get_cache_service()

        health = {"status": "healthy", "type": cache_service.__class__.__name__}

        if hasattr(cache_service, "health_check"):
            detailed_health = await cache_service.health_check()
            health.update(detailed_health)

        logger.info("Verificação de saúde do cache realizada")
        return health
    except Exception as e:
        logger.error(f"Erro na verificação de saúde do cache: {e}")
        return {"status": "unhealthy", "error": "Não foi possível verificar a saúde do cache."}


@router.post("/api/cache/cleanup")
async def cleanup_expired_cache() -> Dict[str, Any]:
    """Manually trigger cleanup of expired cache entries"""
    try:
        cache_service = get_cache_service()

        if hasattr(cache_service, "cleanup_expired"):
            result = await cache_service.cleanup_expired()
            logger.info(f"Limpeza manual do cache: {result}")
            return {"status": "success", "cleaned": result}
        else:
            return {"status": "success", "message": "No cleanup needed for this cache type"}

    except Exception as e:
        logger.error(f"Erro na limpeza do cache: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Erro interno do servidor",
                "message": "Não foi possível limpar as entradas expiradas do cache.",
            },
        )


@router.delete("/api/cache/{key}")
async def delete_cache_key(key: str) -> Dict[str, str]:
    """Delete a specific cache key"""
    try:
        cache_service = get_cache_service()
        await cache_service.delete(key)

        logger.info(f"Chave de cache deletada: {key}")
        return {"status": "success", "message": f"Key '{key}' deleted"}
    except Exception as e:
        logger.error(f"Erro ao deletar chave do cache {key}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Erro interno do servidor",
                "message": f"Não foi possível deletar a chave '{key}'.",
            },
        )


@router.get("/api/cache/{key}")
async def get_cache_key(key: str) -> Dict[str, Any]:
    """Get a specific cache key value"""
    try:
        cache_service = get_cache_service()
        value = await cache_service.get(key)

        if value is not None:
            logger.info(f"Chave de cache encontrada: {key}")
            return {"status": "success", "key": key, "value": value}
        else:
            logger.info(f"Chave de cache não encontrada: {key}")
            return {"status": "not_found", "key": key, "value": None}

    except Exception as e:
        logger.error(f"Erro ao buscar chave do cache {key}: {e}")
        raise HTTPException(
            status_code=500,
            detail={
                "error": "Erro interno do servidor",
                "message": f"Não foi possível buscar a chave '{key}'.",
            },
        )
