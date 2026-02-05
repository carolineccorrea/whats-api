from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from src.application.use_cases.initialize_session import InitializeSessionUseCase
from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer
from src.infrastructure.services.dependency_container import (
    get_initialize_session_usecase,
    get_session_initializer
)
from src.logger import get_logger

logger = get_logger("session_controller")

router = APIRouter(tags=["🔐 Session Management"])


# ============================================================================
# REQUEST/RESPONSE DTOs
# ============================================================================

class InitializeSessionRequest(BaseModel):
    """Request para inicializar uma sessão"""
    session_name: str = Field(..., min_length=1, max_length=100, description="Nome da sessão")
    config: Optional[Dict[str, Any]] = Field(None, description="Configuração customizada (opcional)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_name": "default",
                "config": {
                    "noweb": {
                        "store": {
                            "enabled": True,
                            "full_sync": True
                        }
                    }
                }
            }
        }


class SessionStatusRequest(BaseModel):
    """Request para obter status de sessão"""
    session_name: str = Field(..., min_length=1, max_length=100, description="Nome da sessão")


class DeleteSessionRequest(BaseModel):
    """Request para deletar uma sessão"""
    session_name: str = Field(..., min_length=1, max_length=100, description="Nome da sessão")


class SessionResponse(BaseModel):
    """Response padrão para operações de sessão"""
    status: str = Field(..., description="'success' ou 'error'")
    session_name: str = Field(..., description="Nome da sessão")
    message: str = Field(..., description="Mensagem descritiva")
    session_status: Optional[str] = Field(None, description="Status da sessão (STOPPED, CONNECTED, etc)")
    store_enabled: Optional[bool] = Field(None, description="Se NOWEB store está habilitado")
    config: Optional[Dict[str, Any]] = Field(None, description="Configuração da sessão")


class QRCodeResponse(BaseModel):
    """Response para obter QR code"""
    status: str = Field(..., description="'success' ou 'error'")
    session_name: str = Field(..., description="Nome da sessão")
    session_status: str = Field(..., description="Status da sessão")
    qrcode: Optional[str] = Field(None, description="QR code em base64")
    message: str = Field(..., description="Mensagem descritiva")


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post(
    "/api/sessions/initialize",
    response_model=SessionResponse,
    summary="Inicializar Sessão",
    description="Garante que uma sessão existe e está configurada com NOWEB store habilitado"
)
async def initialize_session(
    request: InitializeSessionRequest,
    usecase: InitializeSessionUseCase = Depends(get_initialize_session_usecase)
) -> SessionResponse:
    """
    Inicializa uma sessão.
    
    - Se não existe, cria nova
    - Se existe, garante que NOWEB store está habilitado
    - Se falta config, atualiza com defaults
    
    Returns:
        SessionResponse com status da operação
    """
    logger.info(f"📥 POST /api/sessions/initialize - {request.session_name}")
    
    try:
        result = await usecase.execute(
            session_name=request.session_name,
            config=request.config
        )
        
        if result.get("status") == "error":
            logger.warning(f"⚠️ Erro na inicialização: {result.get('message')}")
            return SessionResponse(
                status="error",
                session_name=request.session_name,
                message=result.get("message", "Erro ao inicializar sessão"),
                session_status=None,
                store_enabled=None
            )
        
        logger.info(f"✅ Sessão {request.session_name} inicializada")
        return SessionResponse(
            status="success",
            session_name=result.get("session_name", request.session_name),
            message=result.get("message", "Sessão inicializada com sucesso"),
            session_status=result.get("session_status"),
            store_enabled=result.get("store_enabled"),
            config=result.get("config")
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao inicializar sessão: {str(e)}"
        )


@router.get(
    "/api/sessions/{session_name}/status",
    response_model=SessionResponse,
    summary="Obter Status de Sessão",
    description="Verifica o status atual de uma sessão"
)
async def get_session_status(
    session_name: str,
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
) -> SessionResponse:
    """
    Obtém o status de uma sessão.
    
    Args:
        session_name: Nome da sessão
        
    Returns:
        SessionResponse com status atual
    """
    logger.info(f"📥 GET /api/sessions/{session_name}/status")
    
    try:
        status_data = await initializer.get_session_status(session_name)
        
        if not status_data:
            logger.warning(f"⚠️ Sessão {session_name} não encontrada")
            return SessionResponse(
                status="error",
                session_name=session_name,
                message=f"Sessão {session_name} não encontrada",
                session_status=None,
                store_enabled=None
            )
        
        # Safe nested access - handle None values
        config = status_data.get("config") or {}
        noweb = config.get("noweb") or {}
        store = noweb.get("store") or {}
        store_enabled = store.get("enabled", False)

        
        logger.info(f"✅ Status de {session_name}: {status_data.get('status')}")
        return SessionResponse(
            status="success",
            session_name=session_name,
            message=f"Status: {status_data.get('status')}",
            session_status=status_data.get("status"),
            store_enabled=store_enabled,
            config=status_data.get("config")
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao obter status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter status: {str(e)}"
        )


@router.get(
    "/api/sessions/{session_name}/qr",
    response_model=QRCodeResponse,
    summary="Obter QR Code de Sessão",
    description="Obtém o QR code para escanear e conectar a sessão"
)
async def get_session_qr(
    session_name: str,
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
) -> QRCodeResponse:
    """
    Obtém o QR code de uma sessão.
    
    Args:
        session_name: Nome da sessão
        
    Returns:
        QRCodeResponse com QR code em base64
    """
    logger.info(f"📥 GET /api/sessions/{session_name}/qr")
    
    try:
        qr_data = await initializer.get_session_qr(session_name)
        
        logger.info(f"✅ QR code obtido para {session_name}")
        return QRCodeResponse(
            status="success",
            session_name=session_name,
            session_status=qr_data.get("status"),
            qrcode=qr_data.get("qrcode"),
            message=qr_data.get("message", "QR code obtido com sucesso")
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao obter QR code: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter QR code: {str(e)}"
        )


@router.delete(
    "/api/sessions/{session_name}",
    response_model=SessionResponse,
    summary="Deletar Sessão",
    description="Remove uma sessão completamente"
)
async def delete_session(
    session_name: str,
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
) -> SessionResponse:
    """
    Deleta uma sessão.
    
    Args:
        session_name: Nome da sessão
        
    Returns:
        SessionResponse com resultado da operação
    """
    logger.info(f"📥 DELETE /api/sessions/{session_name}")
    
    try:
        success = await initializer.delete_session(session_name)
        
        if not success:
            logger.warning(f"⚠️ Erro ao deletar {session_name}")
            return SessionResponse(
                status="error",
                session_name=session_name,
                message=f"Erro ao deletar sessão {session_name}",
                session_status=None,
                store_enabled=None
            )
        
        logger.info(f"✅ Sessão {session_name} deletada")
        return SessionResponse(
            status="success",
            session_name=session_name,
            message=f"Sessão {session_name} deletada com sucesso",
            session_status=None,
            store_enabled=None
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao deletar: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao deletar sessão: {str(e)}"
        )
    store_enabled: Optional[bool] = Field(None, description="Se NOWEB store está habilitado")
    config: Optional[Dict[str, Any]] = Field(None, description="Configuração da sessão")


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.post(
    "/api/sessions/initialize",
    response_model=SessionResponse,
    summary="Inicializar Sessão",
    description="Garante que uma sessão existe e está configurada com NOWEB store habilitado"
)
async def initialize_session(
    request: InitializeSessionRequest,
    usecase: InitializeSessionUseCase = Depends(get_initialize_session_usecase)
) -> SessionResponse:
    """
    Inicializa uma sessão.
    
    - Se não existe, cria nova
    - Se existe, garante que NOWEB store está habilitado
    - Se falta config, atualiza com defaults
    
    Returns:
        SessionResponse com status da operação
    """
    logger.info(f"📥 POST /api/sessions/initialize - {request.session_name}")
    
    try:
        result = await usecase.execute(
            session_name=request.session_name,
            config=request.config
        )
        
        if result.get("status") == "error":
            logger.warning(f"⚠️ Erro na inicialização: {result.get('message')}")
            return SessionResponse(
                status="error",
                session_name=request.session_name,
                message=result.get("message", "Erro ao inicializar sessão"),
                session_status=None,
                store_enabled=None
            )
        
        logger.info(f"✅ Sessão {request.session_name} inicializada")
        return SessionResponse(
            status="success",
            session_name=result.get("session_name", request.session_name),
            message=result.get("message", "Sessão inicializada com sucesso"),
            session_status=result.get("session_status"),
            store_enabled=result.get("store_enabled"),
            config=result.get("config")
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao inicializar sessão: {str(e)}"
        )


@router.get(
    "/api/sessions/{session_name}/status",
    response_model=SessionResponse,
    summary="Obter Status de Sessão",
    description="Verifica o status atual de uma sessão"
)
async def get_session_status(
    session_name: str,
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
) -> SessionResponse:
    """
    Obtém o status de uma sessão.
    
    Args:
        session_name: Nome da sessão
        
    Returns:
        SessionResponse com status atual
    """
    logger.info(f"📥 GET /api/sessions/{session_name}/status")
    
    try:
        status_data = await initializer.get_session_status(session_name)
        
        if not status_data:
            logger.warning(f"⚠️ Sessão {session_name} não encontrada")
            return SessionResponse(
                status="error",
                session_name=session_name,
                message=f"Sessão {session_name} não encontrada",
                session_status=None,
                store_enabled=None
            )
        
        # Safe nested access - handle None values
        config = status_data.get("config") or {}
        noweb = config.get("noweb") or {}
        store = noweb.get("store") or {}
        store_enabled = store.get("enabled", False)
        
        logger.info(f"✅ Status de {session_name}: {status_data.get('status')}")
        return SessionResponse(
            status="success",
            session_name=session_name,
            message=f"Status: {status_data.get('status')}",
            session_status=status_data.get("status"),
            store_enabled=store_enabled,
            config=status_data.get("config")
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao obter status: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter status: {str(e)}"
        )


@router.delete(
    "/api/sessions/{session_name}",
    response_model=SessionResponse,
    summary="Deletar Sessão",
    description="Remove uma sessão completamente"
)
async def delete_session(
    session_name: str,
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
) -> SessionResponse:
    """
    Deleta uma sessão.
    
    Args:
        session_name: Nome da sessão
        
    Returns:
        SessionResponse com resultado da operação
    """
    logger.info(f"📥 DELETE /api/sessions/{session_name}")
    
    try:
        success = await initializer.delete_session(session_name)
        
        if not success:
            logger.warning(f"⚠️ Erro ao deletar {session_name}")
            return SessionResponse(
                status="error",
                session_name=session_name,
                message=f"Erro ao deletar sessão {session_name}",
                session_status=None,
                store_enabled=None
            )
        
        logger.info(f"✅ Sessão {session_name} deletada")
        return SessionResponse(
            status="success",
            session_name=session_name,
            message=f"Sessão {session_name} deletada com sucesso",
            session_status=None,
            store_enabled=None
        )
        
    except Exception as e:
        logger.error(f"❌ Erro ao deletar: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao deletar sessão: {str(e)}"
        )
async def ping():
    """Check if WAHA is responding"""
    try:
        return await session_management.ping()
    except Exception as e:
        logger.error(f"Error pinging WAHA: {e}")
        raise HTTPException(status_code=500, detail=f"Error pinging WAHA: {str(e)}")