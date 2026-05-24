"""
Dependency Container - Injeção de Dependências
Responsabilidade: Gerenciar ciclo de vida de serviços e use cases
Aplicar Dependency Inversion Principle e IoC
"""

from functools import lru_cache

from fastapi import Depends

from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.application.use_cases.get_chat_messages import GetChatMessagesUseCase
from src.application.use_cases.get_chat_picture import GetChatPictureUseCase
from src.application.use_cases.get_chats import GetChatsUseCase
from src.application.use_cases.get_chats_detailed import GetChatsDetailedUseCase
from src.application.use_cases.get_chats_with_messages import GetChatsWithMessagesUseCase
from src.application.use_cases.initialize_session import InitializeSessionUseCase
from src.application.use_cases.send_message import SendMessageUseCase
from src.config import settings
from src.infrastructure.adapters.httpx_client import HttpxClient
from src.infrastructure.adapters.session_api_client import SessionApiClient
from src.infrastructure.adapters.waha_message_service import WAHAMessageService
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer
from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("dependency_container")


# ============================================================================
# SERVICES (Singletons)
# ============================================================================


@lru_cache(maxsize=1)
def get_whatsapp_service() -> WAHAService:
    """Obtém instância singleton de WAHAService"""
    logger.info("📦 Inicializando WAHAService (singleton)")
    return WAHAService()


@lru_cache(maxsize=1)
def get_cache() -> any:
    """Obtém instância singleton de Cache Service"""
    logger.info("📦 Inicializando Cache Service (singleton)")
    return get_cache_service()


@lru_cache(maxsize=1)
def get_http_client() -> HttpxClient:
    """Obtém instância singleton de HTTP Client"""
    import os
    verify_ssl = os.getenv("SSL_VERIFY", "true").lower() not in ("false", "0", "no")
    logger.info(f"📦 Inicializando HttpxClient (verify_ssl={verify_ssl})")
    return HttpxClient(verify=verify_ssl, timeout=10.0)


@lru_cache(maxsize=1)
def get_message_service() -> WAHAMessageService:
    """Obtém instância singleton de Message Service"""
    logger.info("📦 Inicializando WAHAMessageService (singleton)")
    return WAHAMessageService()


@lru_cache(maxsize=1)
def get_session_api_client() -> SessionApiClient:
    """Obtém instância singleton de Session API Client"""
    logger.info("📦 Inicializando SessionApiClient (singleton)")
    waha_url = settings.WAHA_BASE_URL
    api_key = settings.WAHA_API_KEY
    http_client = get_http_client()
    logger.info(
        f"📦 SessionApiClient usando URL: {waha_url}, API Key: {'***' + api_key[-4:] if api_key else 'NÃO CONFIGURADA'}"
    )
    return SessionApiClient(waha_url, api_key, http_client)


@lru_cache(maxsize=1)
def get_session_initializer() -> WAHASessionInitializer:
    """Obtém instância singleton de Session Initializer"""
    logger.info("📦 Inicializando WAHASessionInitializer (singleton)")
    api_client = get_session_api_client()
    return WAHASessionInitializer(api_client)


# ============================================================================
# USE CASES (Instâncias por requisição)
# ============================================================================


def get_chats_usecase(service: WAHAService = Depends(get_whatsapp_service)) -> GetChatsUseCase:
    """Dependency: GetChatsUseCase"""
    return GetChatsUseCase(service)


def get_chats_detailed_usecase(
    service: WAHAService = Depends(get_whatsapp_service),
) -> GetChatsDetailedUseCase:
    """Dependency: GetChatsDetailedUseCase"""
    return GetChatsDetailedUseCase(service)


def get_chats_with_messages_usecase(
    service: WAHAService = Depends(get_whatsapp_service),
) -> GetChatsWithMessagesUseCase:
    """Dependency: GetChatsWithMessagesUseCase"""
    return GetChatsWithMessagesUseCase(service)


def get_chat_messages_usecase(
    service: WAHAService = Depends(get_whatsapp_service),
) -> GetChatMessagesUseCase:
    """Dependency: GetChatMessagesUseCase"""
    return GetChatMessagesUseCase(service)


def get_chat_picture_usecase(
    service: WAHAService = Depends(get_whatsapp_service),
) -> GetChatPictureUseCase:
    """Dependency: GetChatPictureUseCase"""
    return GetChatPictureUseCase(service)


def get_all_chat_pictures_usecase(
    service: WAHAService = Depends(get_whatsapp_service), cache: any = Depends(get_cache)
) -> GetAllChatPicturesUseCase:
    """Dependency: GetAllChatPicturesUseCase"""
    return GetAllChatPicturesUseCase(service, cache)


def get_send_message_usecase(
    message_service: WAHAMessageService = Depends(get_message_service),
) -> SendMessageUseCase:
    """Dependency: SendMessageUseCase"""
    return SendMessageUseCase(message_service)


def get_initialize_session_usecase(
    initializer: WAHASessionInitializer = Depends(get_session_initializer),
) -> InitializeSessionUseCase:
    """Dependency: InitializeSessionUseCase"""
    return InitializeSessionUseCase(initializer)


# ============================================================================
# HELPERS
# ============================================================================


def reset_singletons():
    """
    Reseta singletons - Útil para testes
    Exemplo:
        from src.infrastructure.services.dependency_container import reset_singletons
        reset_singletons()
    """
    logger.warning("🔄 Resetando singletons do container")
    get_whatsapp_service.cache_clear()
    get_cache.cache_clear()
    get_http_client.cache_clear()
    get_session_api_client.cache_clear()
    get_session_initializer.cache_clear()


def get_all_services():
    """Debug: Retorna dict com todos os serviços"""
    return {
        "whatsapp_service": get_whatsapp_service(),
        "cache_service": get_cache(),
        "http_client": get_http_client(),
        "session_api_client": get_session_api_client(),
        "session_initializer": get_session_initializer(),
    }
