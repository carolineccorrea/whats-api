"""
Chat Controller - Refatorado com Injeção de Dependências
Responsabilidade: Definir endpoints HTTP para gerenciamento de chats
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, Query, Depends
from fastapi.responses import JSONResponse
from src.application.dtos import (
    GetChatsRequest,
    GetChatsDetailedRequest,
    GetChatsWithMessagesRequest,
    GetChatMessagesRequest,
    GetChatPictureRequest,
    ChatResponse,
    ChatWithMessagesResponse
)
from src.application.use_cases.get_chats import GetChatsUseCase
from src.application.use_cases.get_chats_detailed import GetChatsDetailedUseCase
from src.application.use_cases.get_chats_with_messages import GetChatsWithMessagesUseCase
from src.application.use_cases.get_chat_messages import GetChatMessagesUseCase
from src.application.use_cases.get_chat_picture import GetChatPictureUseCase
from src.infrastructure.services.dependency_container import (
    get_chats_usecase,
    get_chats_detailed_usecase,
    get_chats_with_messages_usecase,
    get_chat_messages_usecase,
    get_chat_picture_usecase
)
from src.logger import get_logger

logger = get_logger("chat_controller")

router = APIRouter(tags=["💬 Gestão de Chats"])


# ============================================================================
# ENDPOINTS - GET CHATS
# ============================================================================

@router.get("/chats",
    summary="📱 Listar Todos os Chats com Ordenação",
    description="""
    Obtém a lista completa de chats abertos na sessão padrão do WhatsApp.
    
    ## 🔄 **Opções de Ordenação:**
    - **`smart`** ⭐ - Inteligente (fixados, não arquivados, não lidos, recentes)
    - **`timestamp`** - Por última atividade
    - **`unread`** - Por mensagens não lidas
    - **`name`** - Por nome alfabético
    - **`pinned`** - Fixados primeiro
    """,
    response_model=ChatResponse,
    tags=["💬 Chats"])
async def get_chats_endpoint(
    session: str = Query("default", description="Sessão WhatsApp"),
    sort_by: Optional[str] = Query(
        None,
        description="Critério: smart, timestamp, unread, name, pinned"
    ),
    order: str = Query("desc", description="asc ou desc"),
    # Injeção de dependência - usa container
    usecase: GetChatsUseCase = Depends(get_chats_usecase)
) -> Dict[str, Any]:
    """Buscar chats com opções de ordenação"""
    try:
        logger.info(f"📥 GET /chats - sort_by={sort_by}, order={order}")
        
        chats = await usecase.execute(
            session=session,
            sort_by=sort_by,
            order=order
        )
        
        # Converter para dicts se necessário
        chats_data = []
        for chat in chats:
            if hasattr(chat, '__dict__'):
                chats_data.append(chat.__dict__)
            elif isinstance(chat, dict):
                chats_data.append(chat)
            else:
                chats_data.append({"id": str(chat)})
        
        logger.info(f"✅ {len(chats_data)} chats retornados")
        return {
            "status": "success",
            "data": chats_data,
            "count": len(chats_data),
            "sort_by": sort_by or "default",
            "order": order
        }
    except Exception as e:
        logger.error(f"❌ Erro em get_chats_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "data": [],
                "count": 0,
                "warning": f"Lista de chats indisponível: {str(e)[:100]}"
            }
        )


@router.get("/chats/with-messages",
    summary="💬 Listar Chats com Últimas Mensagens (Paginado)",
    description="""
    Obtém lista de chats com suas últimas mensagens, totalmente paginado e otimizado.
    
    ## ⚡ Otimizações:
    - Carregamento paralelo de mensagens
    - Cache inteligente de chats
    - Paginação eficiente
    """,
    response_model=ChatWithMessagesResponse,
    tags=["💬 Chats", "🆕 Novos"])
async def get_chats_with_messages_endpoint(
    page: int = Query(0, ge=0, description="Página (0-based)"),
    page_size: int = Query(20, ge=1, le=100, description="Chats/página"),
    sort_by: str = Query("smart", description="smart, timestamp, unread, name, pinned"),
    order: str = Query("desc", description="asc ou desc"),
    message_count: int = Query(5, ge=1, le=50, description="Mensagens/chat"),
    session: str = Query("default", description="Sessão WhatsApp"),
    # Injeção de dependência
    usecase: GetChatsWithMessagesUseCase = Depends(get_chats_with_messages_usecase)
) -> Dict[str, Any]:
    """Buscar chats com mensagens paginado"""
    try:
        logger.info(f"📥 GET /chats/with-messages - page={page}, size={page_size}")
        
        result = await usecase.execute(
            session=session,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            order=order,
            message_count=message_count
        )
        
        if result.get("status") == "error":
            logger.warning(f"⚠️ Erro: {result.get('error')}")
        else:
            logger.info(f"✅ {len(result['data'])} chats retornados")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Erro em get_chats_with_messages_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "error": str(e)[:100],
                "data": [],
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_chats": 0,
                    "total_pages": 0,
                    "has_next": False,
                    "has_previous": False
                }
            }
        )


# ============================================================================
# ENDPOINTS - GET CHAT DETAILS
# ============================================================================

@router.get("/{session}/chats",
    summary="📱 Listar Chats por Sessão com Detalhes",
    description="Obtém todos os chats ativos de uma sessão específica",
    response_model=ChatResponse,
    tags=["💬 Chats"])
async def get_session_chats_endpoint(
    session: str,
    sort_by: Optional[str] = Query(None, description="smart, timestamp, unread, name, pinned"),
    order: str = Query("desc", description="asc ou desc"),
    # Injeção de dependência
    usecase: GetChatsDetailedUseCase = Depends(get_chats_detailed_usecase)
) -> Dict[str, Any]:
    """Buscar chats de sessão específica"""
    try:
        logger.info(f"📥 GET /{session}/chats")
        
        if sort_by:
            chats = await usecase.execute(
                session=session,
                sort_by=sort_by,
                order=order
            )
            return {
                "status": "success",
                "data": chats,
                "count": len(chats),
                "sort_by": sort_by,
                "order": order
            }
        else:
            chats = await usecase.execute(session=session)
            return {
                "status": "success",
                "data": chats,
                "count": len(chats)
            }
    except Exception as e:
        logger.error(f"❌ Erro em get_session_chats_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "error": str(e)[:100],
                "data": []
            }
        )


# ============================================================================
# ENDPOINTS - GET CHAT MESSAGES
# ============================================================================

@router.get("/{session}/chats/{chat_id}/messages",
    summary="💬 Obter Mensagens de um Chat",
    description="Retorna as mensagens de um chat específico",
    tags=["💬 Chats", "💭 Mensagens"])
async def get_chat_messages_endpoint(
    session: str,
    chat_id: str,
    limit: int = Query(100, ge=1, le=500, description="Limite de mensagens"),
    # Injeção de dependência
    usecase: GetChatMessagesUseCase = Depends(get_chat_messages_usecase)
) -> Dict[str, Any]:
    """Buscar mensagens de um chat"""
    try:
        logger.info(f"📥 GET /{session}/chats/{chat_id}/messages - limit={limit}")
        
        messages = await usecase.execute(
            session=session,
            chat_id=chat_id,
            limit=limit
        )
        
        return {
            "status": "success",
            "data": messages,
            "count": len(messages),
            "chat_id": chat_id
        }
    except Exception as e:
        logger.error(f"❌ Erro em get_chat_messages_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "error": str(e)[:100],
                "data": []
            }
        )


# ============================================================================
# ENDPOINTS - CONTATOS PERSISTENTES (MongoDB)
# ============================================================================

@router.get("/contacts",
    summary="📇 Listar Contatos (MongoDB)",
    description="""
    Obtém lista de contatos com **dados persistentes no MongoDB**.
    
    ## ⚡ **Benefícios:**
    - **Reduz requisições** para o WhatsApp
    - **Dados persistentes** entre restarts
    - **Fotos salvas** permanentemente
    
    ## 🔑 **Parâmetros:**
    - **company_id**: Identificador da empresa (obrigatório para multi-tenant)
    - **include_pictures**: Se deve incluir fotos de perfil
    - **force_refresh**: Ignora dados salvos e busca do WhatsApp
    """,
    tags=["💬 Chats", "📇 Contatos"])
async def get_contacts_endpoint(
    company_id: str = Query(..., description="ID da empresa (obrigatório)"),
    session: str = Query("default", description="Sessão WhatsApp"),
    include_pictures: bool = Query(False, description="Incluir fotos de perfil"),
    force_refresh: bool = Query(False, description="Forçar busca do WhatsApp")
) -> Dict[str, Any]:
    """Buscar contatos com dados persistentes"""
    try:
        logger.info(f"📥 GET /contacts - company={company_id}, session={session}")
        
        from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
        from src.infrastructure.services.dependency_container import get_whatsapp_service
        from src.application.use_cases.get_contacts_data import GetContactsWithDataUseCase
        
        data_repo = await get_whatsapp_data_repository()
        whatsapp_service = get_whatsapp_service()
        
        usecase = GetContactsWithDataUseCase(
            whatsapp_service=whatsapp_service,
            data_repository=data_repo
        )
        
        result = await usecase.execute(
            company_id=company_id,
            session=session,
            include_pictures=include_pictures,
            force_refresh=force_refresh
        )
        
        return {
            "status": "success",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Erro em get_contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(e)[:100]
            }
        )


@router.post("/contacts/sync",
    summary="🔄 Sincronizar Contatos",
    description="""
    Força sincronização de contatos do WhatsApp para o MongoDB.
    Use quando precisar atualizar os dados.
    """,
    tags=["💬 Chats", "📇 Contatos"])
async def sync_contacts_endpoint(
    company_id: str = Query(..., description="ID da empresa"),
    session: str = Query("default", description="Sessão WhatsApp"),
    sync_pictures: bool = Query(True, description="Sincronizar fotos também")
) -> Dict[str, Any]:
    """Sincronizar contatos do WhatsApp para MongoDB"""
    try:
        logger.info(f"🔄 POST /contacts/sync - company={company_id}")
        
        from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
        from src.infrastructure.services.dependency_container import get_whatsapp_service
        from src.application.use_cases.get_contacts_data import SyncContactsUseCase
        
        data_repo = await get_whatsapp_data_repository()
        whatsapp_service = get_whatsapp_service()
        
        usecase = SyncContactsUseCase(
            whatsapp_service=whatsapp_service,
            data_repository=data_repo
        )
        
        result = await usecase.execute(
            company_id=company_id,
            session=session,
            sync_pictures=sync_pictures
        )
        
        return {
            "status": "success",
            **result
        }
        
    except Exception as e:
        logger.error(f"❌ Erro em sync_contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(e)[:100]
            }
        )


@router.get("/contacts/pictures",
    summary="📸 Fotos de Contatos",
    description="Obtém fotos de perfil salvas no MongoDB",
    tags=["💬 Chats", "📇 Contatos", "🖼️ Mídias"])
async def get_contacts_pictures_endpoint(
    company_id: str = Query(..., description="ID da empresa"),
    chat_ids: str = Query(None, description="IDs dos chats separados por vírgula (opcional)")
) -> Dict[str, Any]:
    """Buscar fotos de contatos salvas"""
    try:
        logger.info(f"📥 GET /contacts/pictures - company={company_id}")
        
        from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
        
        data_repo = await get_whatsapp_data_repository()
        
        if chat_ids:
            ids_list = [cid.strip() for cid in chat_ids.split(",")]
            pictures = await data_repo.get_pictures_bulk(company_id, ids_list)
        else:
            pictures = await data_repo.get_all_pictures(company_id)
        
        return {
            "status": "success",
            "pictures": pictures,
            "count": len(pictures)
        }
        
    except Exception as e:
        logger.error(f"❌ Erro em get_contacts_pictures: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(e)[:100]
            }
        )


@router.get("/contacts/stats",
    summary="📊 Estatísticas de Dados",
    description="Retorna estatísticas dos dados salvos no MongoDB",
    tags=["💬 Chats", "📇 Contatos"])
async def get_contacts_stats_endpoint(
    company_id: str = Query(None, description="ID da empresa (opcional)")
) -> Dict[str, Any]:
    """Ver estatísticas dos dados salvos"""
    try:
        from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
        
        data_repo = await get_whatsapp_data_repository()
        stats = await data_repo.get_stats(company_id)
        
        return {
            "status": "success",
            **stats
        }
        
    except Exception as e:
        logger.error(f"❌ Erro em get_contacts_stats: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(e)[:100]
            }
        )


@router.post("/contacts/fix-names",
    summary="🔧 Corrigir Nomes Null",
    description="Corrige contatos com name: null usando ID como fallback",
    tags=["📇 Contatos"])
async def fix_null_names_endpoint(
    company_id: str = Query(..., description="ID da empresa")
) -> Dict[str, Any]:
    """Corrige contatos com name: null usando ID como fallback"""
    try:
        logger.info(f"🔧 Corrigindo nomes null: company={company_id}")

        from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository

        data_repo = await get_whatsapp_data_repository()

        # Buscar contatos atuais
        contacts = await data_repo.get_contacts(company_id, "default")
        if not contacts:
            return {"status": "error", "message": "Nenhum contato encontrado"}

        # Corrigir nomes null
        fixed_count = 0
        for contact in contacts:
            if contact.get("name") is None or contact.get("name") == "":
                contact["name"] = contact.get("id", "Unknown")
                fixed_count += 1

        # Salvar contatos corrigidos
        await data_repo.save_contacts(company_id, "default", contacts)

        return {
            "status": "success",
            "message": f"{fixed_count} nomes corrigidos para empresa {company_id}",
            "total_contacts": len(contacts),
            "fixed_count": fixed_count
        }

    except Exception as e:
        logger.error(f"❌ Erro ao corrigir nomes: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "error": str(e)[:100]
            }
        )


# ============================================================================
# ENDPOINTS - GET CHAT PICTURE
# ============================================================================

@router.get("/{session}/chats/{chat_id}/picture",
    summary="🖼️ Obter Foto do Chat",
    description="Retorna a foto/avatar de um chat (base64 ou URL)",
    tags=["💬 Chats", "🖼️ Mídias"])
async def get_chat_picture_endpoint(
    session: str,
    chat_id: str,
    # Injeção de dependência
    usecase: GetChatPictureUseCase = Depends(get_chat_picture_usecase)
) -> Dict[str, Any]:
    """Buscar foto de um chat"""
    try:
        logger.info(f"📥 GET /{session}/chats/{chat_id}/picture")
        
        picture_data = await usecase.execute(
            session=session,
            chat_id=chat_id
        )
        
        return {
            "status": "success" if "picture" in picture_data else "error",
            "data": [picture_data] if "picture" in picture_data else [],
            **picture_data
        }
    except Exception as e:
        logger.error(f"❌ Erro em get_chat_picture_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "error": str(e)[:100],
                "data": []
            }
        )

