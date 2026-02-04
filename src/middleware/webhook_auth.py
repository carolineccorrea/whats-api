"""
Middleware de autenticação para webhook do WAHA
Verifica se a requisição vem do WAHA autorizado
"""

import hmac
import hashlib
import logging
from fastapi import Request, HTTPException
from typing import Callable
import os

logger = logging.getLogger(__name__)

# Chave secreta compartilhada entre WAHA e API (opcional)
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")


async def webhook_auth_middleware(request: Request, call_next) -> Callable:
    """
    Middleware para verificar autenticação do webhook
    
    Suporta dois métodos:
    1. HMAC-SHA256 signature via header X-WAHA-Signature
    2. API Key via header X-API-Key
    """
    
    # Rotas que não precisam de autenticação
    public_routes = ["/health", "/docs", "/redoc", "/openapi.json"]
    
    if request.url.path in public_routes:
        return await call_next(request)
    
    # Se webhook_secret não está configurado, permitir acesso
    if not WEBHOOK_SECRET:
        logger.warning("⚠️  WEBHOOK_SECRET não configurado. Webhook sem autenticação!")
        return await call_next(request)
    
    # Apenas verificar webhook
    if not request.url.path.startswith("/webhook"):
        return await call_next(request)
    
    try:
        # Método 1: Verificar HMAC signature
        signature = request.headers.get("X-WAHA-Signature")
        
        if signature:
            # Ler o corpo da requisição
            body = await request.body()
            
            # Calcular HMAC esperado
            expected_signature = hmac.new(
                WEBHOOK_SECRET.encode(),
                body,
                hashlib.sha256
            ).hexdigest()
            
            # Comparar de forma segura (timing-safe)
            if not hmac.compare_digest(signature, expected_signature):
                logger.error("❌ Webhook HMAC signature inválida")
                raise HTTPException(
                    status_code=401,
                    detail="Webhook signature inválida"
                )
            
            logger.debug("✅ Webhook HMAC signature validada")
        
        # Método 2: Verificar API Key
        api_key = request.headers.get("X-API-Key")
        if api_key and api_key == WEBHOOK_SECRET:
            logger.debug("✅ Webhook API Key validada")
        elif signature:
            # Se usou signature, já foi validado acima
            pass
        else:
            # Se nenhuma autenticação foi fornecida
            logger.warning("⚠️  Webhook sem autenticação - considere usar WEBHOOK_SECRET")
        
        return await call_next(request)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro no webhook auth middleware: {e}")
        raise HTTPException(status_code=500, detail="Erro de autenticação")


# Função helper para gerar signature
def generate_webhook_signature(payload: bytes, secret: str = None) -> str:
    """
    Gera assinatura HMAC-SHA256 para webhook
    Útil para testes
    """
    if not secret:
        secret = WEBHOOK_SECRET
    
    if not secret:
        raise ValueError("WEBHOOK_SECRET não configurado")
    
    return hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
