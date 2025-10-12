from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("cache_controller")

router = APIRouter()

@router.get("/api/cache/stats")
async def get_cache_stats() -> Dict[str, Any]:
    """Get comprehensive cache statistics"""
    try:
        cache_service = get_cache_service()
        stats = await cache_service.get_stats()
        
        logger.info("Estatísticas de cache solicitadas")
        return {
            "status": "success",
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Erro ao obter estatísticas do cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/cache/health")
async def cache_health() -> Dict[str, Any]:
    """Check cache health status"""
    try:
        cache_service = get_cache_service()
        
        # Basic health check
        health = {"status": "healthy", "type": cache_service.__class__.__name__}
        
        # Advanced health check for hybrid cache
        if hasattr(cache_service, 'health_check'):
            detailed_health = await cache_service.health_check()
            health.update(detailed_health)
        
        logger.info("Verificação de saúde do cache realizada")
        return health
    except Exception as e:
        logger.error(f"Erro na verificação de saúde do cache: {e}")
        return {"status": "unhealthy", "error": str(e)}

@router.post("/api/cache/cleanup")
async def cleanup_expired_cache() -> Dict[str, Any]:
    """Manually trigger cleanup of expired cache entries"""
    try:
        cache_service = get_cache_service()
        
        if hasattr(cache_service, 'cleanup_expired'):
            result = await cache_service.cleanup_expired()
            logger.info(f"Limpeza manual do cache: {result}")
            return {"status": "success", "cleaned": result}
        else:
            return {"status": "success", "message": "No cleanup needed for this cache type"}
            
    except Exception as e:
        logger.error(f"Erro na limpeza do cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
        raise HTTPException(status_code=500, detail=str(e))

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
        raise HTTPException(status_code=500, detail=str(e))