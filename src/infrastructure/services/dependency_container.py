"""
Dependency Container - Injeção de Dependências
Responsabilidade: Gerenciar ciclo de vida de serviços e use cases
"""
from functools import lru_cache
from fastapi import Depends
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer
from src.infrastructure.cache.cache_factory import get_cache_service
from src.application.use_cases.get_chats import GetChatsUseCase
from src.application.use_cases.get_chats_detailed import GetChatsDetailedUseCase
from src.application.use_cases.get_chats_with_messages import GetChatsWithMessagesUseCase
from src.application.use_cases.get_chat_messages import GetChatMessagesUseCase
from src.application.use_cases.get_chat_picture import GetChatPictureUseCase
from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.application.use_cases.send_message import SendMessageUseCase
from src.application.use_cases.initialize_session import InitializeSessionUseCase
from src.logger import get_logger
import os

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
def get_session_initializer() -> WAHASessionInitializer:
    """Obtém instância singleton de Session Initializer"""
    logger.info("📦 Inicializando WAHASessionInitializer (singleton)")
    waha_url = os.getenv("WAHA_URL", "https://waha-dev-5rg74alv5a-uc.a.run.app")
    api_key = os.getenv("WAHA_API_KEY", "")
    return WAHASessionInitializer(waha_url, api_key)


# ============================================================================
# USE CASES (Instâncias por requisição)
# ============================================================================

def get_chats_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatsUseCase:
    """Dependency: GetChatsUseCase"""
    return GetChatsUseCase(service)


def get_chats_detailed_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatsDetailedUseCase:
    """Dependency: GetChatsDetailedUseCase"""
    return GetChatsDetailedUseCase(service)


def get_chats_with_messages_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatsWithMessagesUseCase:
    """Dependency: GetChatsWithMessagesUseCase"""
    return GetChatsWithMessagesUseCase(service)


def get_chat_messages_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatMessagesUseCase:
    """Dependency: GetChatMessagesUseCase"""
    return GetChatMessagesUseCase(service)


def get_chat_picture_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatPictureUseCase:
    """Dependency: GetChatPictureUseCase"""
    return GetChatPictureUseCase(service)


def get_all_chat_pictures_usecase(
    service: WAHAService = Depends(get_whatsapp_service),
    cache: any = Depends(get_cache)
) -> GetAllChatPicturesUseCase:
    """Dependency: GetAllChatPicturesUseCase"""
    return GetAllChatPicturesUseCase(service, cache)


def get_send_message_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> SendMessageUseCase:
    """Dependency: SendMessageUseCase"""
    # SendMessageUseCase espera IMessageService, não IWhatsAppService
    # Precisamos adaptar aqui ou criar um MessageService adapter
    return SendMessageUseCase(service)


def get_initialize_session_usecase(
    initializer: WAHASessionInitializer = Depends(get_session_initializer)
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
        from src.services.dependency_container import reset_singletons
        reset_singletons()
    """
    logger.warning("🔄 Resetando singletons do container")
    get_whatsapp_service.cache_clear()
    get_cache.cache_clear()
    get_session_initializer.cache_clear()


def get_all_services():
    """Debug: Retorna dict com todos os serviços"""
    return {
        "whatsapp_service": get_whatsapp_service(),
        "cache_service": get_cache(),
        "session_initializer": get_session_initializer(),
    }

