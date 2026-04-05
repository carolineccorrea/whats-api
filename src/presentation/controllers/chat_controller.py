"""
Chat Controller - Refatorado com Injeção de Dependências
Responsabilidade: Definir endpoints HTTP para gerenciamento de chats
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from src.application.dtos import ChatResponse, ChatWithMessagesResponse
from src.application.use_cases.get_chat_messages import GetChatMessagesUseCase
from src.application.use_cases.get_chat_picture import GetChatPictureUseCase
from src.application.use_cases.get_chats import GetChatsUseCase
from src.application.use_cases.get_chats_detailed import GetChatsDetailedUseCase
from src.application.use_cases.get_chats_with_messages import GetChatsWithMessagesUseCase
from src.domain.utils.waha_chat_id import normalize_waha_chat_id
from src.infrastructure.services.dependency_container import (
    get_chat_messages_usecase,
    get_chat_picture_usecase,
    get_chats_detailed_usecase,
    get_chats_usecase,
    get_chats_with_messages_usecase,
)
from src.logger import get_logger

logger = get_logger("chat_controller")

router = APIRouter(tags=["💬 Gestão de Chats"])


# ============================================================================
# ENDPOINTS - GET CHATS
# ============================================================================


@router.get(
    "/chats",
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
    tags=["💬 Chats"],
)
async def get_chats_endpoint(
    session: str = Query("default", description="Sessão WhatsApp"),
    sort_by: Optional[str] = Query(
        None, description="Critério: smart, timestamp, unread, name, pinned"
    ),
    order: str = Query("desc", description="asc ou desc"),
    # Injeção de dependência - usa container
    usecase: GetChatsUseCase = Depends(get_chats_usecase),
) -> Dict[str, Any]:
    """Buscar chats com opções de ordenação"""
    try:
        logger.info(f"📥 GET /chats - sort_by={sort_by}, order={order}")

        chats = await usecase.execute(session=session, sort_by=sort_by, order=order)

        # Converter para dicts e filtrar status@broadcast
        chats_data = []
        for chat in chats:
            if hasattr(chat, "__dict__"):
                c = chat.__dict__
            elif isinstance(chat, dict):
                c = chat
            else:
                c = {"id": str(chat)}
            if c.get("id") != "status@broadcast":
                chats_data.append(c)

        logger.info(f"✅ {len(chats_data)} chats reais retornados (status@broadcast filtrado)")

        response: dict = {
            "status": "success",
            "data": chats_data,
            "count": len(chats_data),
            "sort_by": sort_by or "default",
            "order": order,
            "error": None,
            "error_type": None,
            "suggestion": None,
            "message": None,
        }

        # Tentar MongoDB como fallback quando WAHA store vazio
        try:
            import asyncio as _asyncio
            from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
            data_repo = await get_whatsapp_data_repository()

            if len(chats_data) > 0:
                # WAHA tem dados → persistir em background
                async def _save_bg(repo, sess, chats):
                    for c in chats:
                        await repo.upsert_single_chat(sess, c)
                    logger.info(f"💾 {len(chats)} chats persistidos no MongoDB via /chats")
                _asyncio.create_task(_save_bg(data_repo, session, chats_data))
            else:
                # WAHA vazio → fallback MongoDB
                cached = await data_repo.get_indexed_chats(session, limit=200)
                if cached:
                    logger.info(f"📦 Usando {len(cached)} chats do cache MongoDB")
                    response["data"] = cached
                    response["count"] = len(cached)
                    response["_fromCache"] = True
                    response["suggestion"] = (
                        "Exibindo conversas salvas. "
                        "O WhatsApp ainda está sincronizando — novas mensagens aparecerão em breve."
                    )
                else:
                    response["syncing"] = True
                    response["suggestion"] = (
                        "O WhatsApp está conectado mas o histórico ainda não sincronizou. "
                        "Novas mensagens aparecerão automaticamente. "
                        "Aguarde alguns minutos após escanear o QR code."
                    )
        except Exception as repo_err:
            logger.warning(f"⚠️ MongoDB indisponível para /chats: {repo_err}")
            if len(chats_data) == 0:
                response["syncing"] = True
                response["suggestion"] = (
                    "O WhatsApp está conectado mas o histórico ainda não sincronizou. "
                    "Novas mensagens aparecerão automaticamente."
                )

        return response
    except Exception as e:
        logger.error(f"❌ Erro em get_chats_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "data": [],
                "count": 0,
                "warning": f"Lista de chats indisponível: {str(e)[:100]}",
            },
        )


@router.get(
    "/chats/with-messages",
    summary="💬 Listar Chats com Últimas Mensagens (Paginado)",
    description="""
    Obtém lista de chats com suas últimas mensagens, totalmente paginado e otimizado.

    ## ⚡ Otimizações:
    - Carregamento paralelo de mensagens
    - Cache inteligente de chats
    - Paginação eficiente
    """,
    response_model=ChatWithMessagesResponse,
    tags=["💬 Chats", "🆕 Novos"],
)
async def get_chats_with_messages_endpoint(
    page: int = Query(0, ge=0, description="Página (0-based)"),
    page_size: int = Query(20, ge=1, le=100, description="Chats/página"),
    sort_by: str = Query("smart", description="smart, timestamp, unread, name, pinned"),
    order: str = Query("desc", description="asc ou desc"),
    message_count: int = Query(5, ge=1, le=50, description="Mensagens/chat"),
    session: str = Query("default", description="Sessão WhatsApp"),
    # Injeção de dependência
    usecase: GetChatsWithMessagesUseCase = Depends(get_chats_with_messages_usecase),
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
            message_count=message_count,
        )

        if result.get("status") == "error":
            logger.warning(f"⚠️ Erro: {result.get('error')}")
        else:
            # Filtrar status@broadcast (canal interno do WhatsApp, não é chat real)
            real_data = [
                item for item in result.get("data", [])
                if (item.get("chat", {}).get("id") or "") != "status@broadcast"
            ]
            result["data"] = real_data
            data_count = len(real_data)
            logger.info(f"✅ {data_count} chats reais retornados (status@broadcast filtrado)")

            # Tentar MongoDB como fallback ou persistir dados do WAHA
            try:
                import asyncio as _asyncio
                from src.infrastructure.repositories.whatsapp_data_repository import get_whatsapp_data_repository
                data_repo = await get_whatsapp_data_repository()

                if data_count > 0:
                    # WAHA tem dados reais → persistir no índice MongoDB em background
                    async def _save_chats_background(repo, sess, chats):
                        for item in chats:
                            chat = item.get("chat", {})
                            last_msgs = item.get("lastMessages", [])
                            last_msg = last_msgs[-1] if last_msgs else None
                            await repo.upsert_single_chat(sess, {
                                "id": chat.get("id"),
                                "name": chat.get("name"),
                                "isGroup": chat.get("isGroup", False),
                                "timestamp": chat.get("timestamp", 0),
                                "unreadCount": chat.get("unreadCount", 0),
                                "lastMessage": {
                                    "body": last_msg.get("body", "") if last_msg else "",
                                    "timestamp": last_msg.get("timestamp", 0) if last_msg else 0,
                                    "fromMe": last_msg.get("fromMe", False) if last_msg else False,
                                    "hasMedia": last_msg.get("hasMedia", False) if last_msg else False,
                                    "type": "chat",
                                } if last_msg else None,
                            })
                        logger.info(f"💾 {len(chats)} chats persistidos no MongoDB")
                    _asyncio.create_task(_save_chats_background(data_repo, session, real_data))

                else:
                    # WAHA está vazio → tentar fallback do MongoDB
                    cached_chats = await data_repo.get_indexed_chats(session, limit=page_size)
                    if cached_chats:
                        logger.info(f"📦 Usando {len(cached_chats)} chats do cache MongoDB")
                        # Converter formato indexado para formato esperado pelo frontend
                        result["data"] = [
                            {
                                "chat": c,
                                "lastMessages": ([{
                                    "body": c["lastMessage"]["body"] if c.get("lastMessage") else "",
                                    "timestamp": c["lastMessage"]["timestamp"] if c.get("lastMessage") else 0,
                                    "fromMe": c["lastMessage"]["fromMe"] if c.get("lastMessage") else False,
                                    "hasMedia": False,
                                }] if c.get("lastMessage") else []),
                                "lastReceivedMessage": None,
                                "messageStats": {"total": 0, "receivedCount": 0, "sentCount": 0},
                                "_fromCache": True,
                            }
                            for c in cached_chats
                        ]
                        result["count"] = len(cached_chats)
                        result["_fromCache"] = True
                        result["suggestion"] = (
                            "Exibindo conversas salvas. "
                            "O WhatsApp ainda está sincronizando — novas mensagens aparecerão em breve."
                        )
                    else:
                        # Nenhum dado em nenhum lugar
                        result["syncing"] = True
                        result["suggestion"] = (
                            "O WhatsApp está conectado mas o histórico ainda não sincronizou. "
                            "Novas mensagens aparecerão automaticamente. "
                            "Aguarde alguns minutos após escanear o QR code."
                        )
            except Exception as repo_err:
                logger.warning(f"⚠️ MongoDB não disponível para fallback: {repo_err}")
                if data_count == 0 and not result.get("suggestion"):
                    result["syncing"] = True
                    result["suggestion"] = (
                        "O WhatsApp está conectado mas o histórico ainda não sincronizou. "
                        "Novas mensagens aparecerão automaticamente."
                    )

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
                    "has_previous": False,
                },
            },
        )


# ============================================================================
# ENDPOINTS - MENSAGENS (ATALHO COMPATÍVEL COM DOCUMENTAÇÃO DA API)
# ============================================================================
# Na WAHA, mensagens vêm de GET /api/{session}/chats/{chatId}/messages
# (https://waha.devlike.pro/docs/how-to/chats/). Este atalho aceita apenas
# dígitos ou chatId completo e delega ao mesmo caso de uso.


@router.get(
    "/{session}/messages/{phone_number}",
    summary="💬 Mensagens por telefone ou chatId (atalho)",
    description="""
Compatível com a rota documentada na API: **GET** `/api/{session}/messages/{phone_number}`.

Converte **telefone** (somente dígitos, DDI+número, sem `+`) em `chatId` WAHA (`{digits}@c.us`),
conforme [Send messages / chatId](https://waha.devlike.pro/docs/how-to/send-messages/).

Também aceita `chatId` já qualificado (`...@c.us`, `...@g.us`, etc.). O sufixo interno
`@s.whatsapp.net` é normalizado para `@c.us`, como recomendado pela WAHA.

A busca efetiva usa o mesmo fluxo que
`GET /api/{session}/chats/{chatId}/messages` → WAHA
`GET /api/{session}/chats/{chatId}/messages` ([Read messages](https://waha.devlike.pro/docs/how-to/chats/)).
""",
    tags=["💬 Chats", "💭 Mensagens"],
)
async def get_messages_by_phone_endpoint(
    session: str,
    phone_number: str,
    limit: int = Query(100, ge=1, le=500, description="Limite de mensagens (WAHA: query limit)"),
    usecase: GetChatMessagesUseCase = Depends(get_chat_messages_usecase),
) -> Dict[str, Any]:
    """Lista mensagens usando telefone simplificado ou chatId completo."""
    try:
        chat_id = normalize_waha_chat_id(phone_number)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    try:
        logger.info(
            "📥 GET /%s/messages/%s → chat_id=%s limit=%s",
            session,
            phone_number,
            chat_id,
            limit,
        )
        messages = await usecase.execute(
            session=session,
            chat_id=chat_id,
            limit=limit,
        )
        return {
            "status": "success",
            "data": messages,
            "count": len(messages),
            "chat_id": chat_id,
            "session": session,
        }
    except Exception as e:
        logger.error(
            "❌ Erro em get_messages_by_phone_endpoint: %s",
            str(e),
            exc_info=True,
        )
        return JSONResponse(
            status_code=200,
            content={
                "status": "error",
                "error": str(e)[:100],
                "data": [],
                "chat_id": chat_id,
            },
        )


# ============================================================================
# ENDPOINTS - GET CHAT DETAILS
# ============================================================================


@router.get(
    "/{session}/chats",
    summary="📱 Listar Chats por Sessão com Detalhes",
    description="Obtém todos os chats ativos de uma sessão específica",
    response_model=ChatResponse,
    tags=["💬 Chats"],
)
async def get_session_chats_endpoint(
    session: str,
    sort_by: Optional[str] = Query(None, description="smart, timestamp, unread, name, pinned"),
    order: str = Query("desc", description="asc ou desc"),
    # Injeção de dependência
    usecase: GetChatsDetailedUseCase = Depends(get_chats_detailed_usecase),
) -> Dict[str, Any]:
    """Buscar chats de sessão específica"""
    try:
        logger.info(f"📥 GET /{session}/chats")

        if sort_by:
            chats = await usecase.execute(session=session, sort_by=sort_by, order=order)
            return {
                "status": "success",
                "data": chats,
                "count": len(chats),
                "sort_by": sort_by,
                "order": order,
            }
        else:
            chats = await usecase.execute(session=session)
            return {"status": "success", "data": chats, "count": len(chats)}
    except Exception as e:
        logger.error(f"❌ Erro em get_session_chats_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200, content={"status": "error", "error": str(e)[:100], "data": []}
        )


# ============================================================================
# ENDPOINTS - GET CHAT MESSAGES
# ============================================================================


@router.get(
    "/{session}/chats/{chat_id}/messages",
    summary="💬 Obter Mensagens de um Chat",
    description="Retorna as mensagens de um chat específico",
    tags=["💬 Chats", "💭 Mensagens"],
)
async def get_chat_messages_endpoint(
    session: str,
    chat_id: str,
    limit: int = Query(100, ge=1, le=500, description="Limite de mensagens"),
    # Injeção de dependência
    usecase: GetChatMessagesUseCase = Depends(get_chat_messages_usecase),
) -> Dict[str, Any]:
    """Buscar mensagens de um chat"""
    try:
        logger.info(f"📥 GET /{session}/chats/{chat_id}/messages - limit={limit}")

        messages = await usecase.execute(session=session, chat_id=chat_id, limit=limit)

        return {"status": "success", "data": messages, "count": len(messages), "chat_id": chat_id}
    except Exception as e:
        logger.error(f"❌ Erro em get_chat_messages_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200, content={"status": "error", "error": str(e)[:100], "data": []}
        )


# ============================================================================
# ENDPOINTS - CONTATOS PERSISTENTES (MongoDB)
# ============================================================================


@router.get(
    "/contacts",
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
    tags=["💬 Chats", "📇 Contatos"],
)
async def get_contacts_endpoint(
    company_id: str = Query(..., description="ID da empresa (obrigatório)"),
    session: str = Query("default", description="Sessão WhatsApp"),
    include_pictures: bool = Query(False, description="Incluir fotos de perfil"),
    force_refresh: bool = Query(False, description="Forçar busca do WhatsApp"),
) -> Dict[str, Any]:
    """Buscar contatos com dados persistentes"""
    try:
        logger.info(f"📥 GET /contacts - company={company_id}, session={session}")

        from src.application.use_cases.get_contacts_data import GetContactsWithDataUseCase
        from src.infrastructure.repositories.whatsapp_data_repository import (
            get_whatsapp_data_repository,
        )
        from src.infrastructure.services.dependency_container import get_whatsapp_service

        data_repo = await get_whatsapp_data_repository()
        whatsapp_service = get_whatsapp_service()

        usecase = GetContactsWithDataUseCase(
            whatsapp_service=whatsapp_service, data_repository=data_repo
        )

        result = await usecase.execute(
            company_id=company_id,
            session=session,
            include_pictures=include_pictures,
            force_refresh=force_refresh,
        )

        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"❌ Erro em get_contacts: {str(e)}", exc_info=True)
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)[:100]})


@router.post(
    "/contacts/sync",
    summary="🔄 Sincronizar Contatos",
    description="""
    Força sincronização de contatos do WhatsApp para o MongoDB.
    Use quando precisar atualizar os dados.
    """,
    tags=["💬 Chats", "📇 Contatos"],
)
async def sync_contacts_endpoint(
    company_id: str = Query(..., description="ID da empresa"),
    session: str = Query("default", description="Sessão WhatsApp"),
    sync_pictures: bool = Query(True, description="Sincronizar fotos também"),
) -> Dict[str, Any]:
    """Sincronizar contatos do WhatsApp para MongoDB"""
    try:
        logger.info(f"🔄 POST /contacts/sync - company={company_id}")

        from src.application.use_cases.get_contacts_data import SyncContactsUseCase
        from src.infrastructure.repositories.whatsapp_data_repository import (
            get_whatsapp_data_repository,
        )
        from src.infrastructure.services.dependency_container import get_whatsapp_service

        data_repo = await get_whatsapp_data_repository()
        whatsapp_service = get_whatsapp_service()

        usecase = SyncContactsUseCase(whatsapp_service=whatsapp_service, data_repository=data_repo)

        result = await usecase.execute(
            company_id=company_id, session=session, sync_pictures=sync_pictures
        )

        return {"status": "success", **result}

    except Exception as e:
        logger.error(f"❌ Erro em sync_contacts: {str(e)}", exc_info=True)
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)[:100]})


@router.get(
    "/contacts/pictures",
    summary="📸 Fotos de Contatos",
    description="Obtém fotos de perfil salvas no MongoDB",
    tags=["💬 Chats", "📇 Contatos", "🖼️ Mídias"],
)
async def get_contacts_pictures_endpoint(
    company_id: str = Query(..., description="ID da empresa"),
    chat_ids: str = Query(None, description="IDs dos chats separados por vírgula (opcional)"),
) -> Dict[str, Any]:
    """Buscar fotos de contatos salvas"""
    try:
        logger.info(f"📥 GET /contacts/pictures - company={company_id}")

        from src.infrastructure.repositories.whatsapp_data_repository import (
            get_whatsapp_data_repository,
        )

        data_repo = await get_whatsapp_data_repository()

        if chat_ids:
            ids_list = [cid.strip() for cid in chat_ids.split(",")]
            pictures = await data_repo.get_pictures_bulk(company_id, ids_list)
        else:
            pictures = await data_repo.get_all_pictures(company_id)

        return {"status": "success", "pictures": pictures, "count": len(pictures)}

    except Exception as e:
        logger.error(f"❌ Erro em get_contacts_pictures: {str(e)}", exc_info=True)
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)[:100]})


@router.get(
    "/contacts/stats",
    summary="📊 Estatísticas de Dados",
    description="Retorna estatísticas dos dados salvos no MongoDB",
    tags=["💬 Chats", "📇 Contatos"],
)
async def get_contacts_stats_endpoint(
    company_id: str = Query(None, description="ID da empresa (opcional)")
) -> Dict[str, Any]:
    """Ver estatísticas dos dados salvos"""
    try:
        from src.infrastructure.repositories.whatsapp_data_repository import (
            get_whatsapp_data_repository,
        )

        data_repo = await get_whatsapp_data_repository()
        stats = await data_repo.get_stats(company_id)

        return {"status": "success", **stats}

    except Exception as e:
        logger.error(f"❌ Erro em get_contacts_stats: {str(e)}", exc_info=True)
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)[:100]})


# ============================================================================
# ENDPOINTS - GET CHAT PICTURE
# ============================================================================


@router.get(
    "/{session}/chats/{chat_id}/picture",
    summary="🖼️ Obter Foto do Chat",
    description="Retorna a foto/avatar de um chat (base64 ou URL)",
    tags=["💬 Chats", "🖼️ Mídias"],
)
async def get_chat_picture_endpoint(
    session: str,
    chat_id: str,
    # Injeção de dependência
    usecase: GetChatPictureUseCase = Depends(get_chat_picture_usecase),
) -> Dict[str, Any]:
    """Buscar foto de um chat"""
    try:
        logger.info(f"📥 GET /{session}/chats/{chat_id}/picture")

        picture_data = await usecase.execute(session=session, chat_id=chat_id)

        return {
            "status": "success" if "picture" in picture_data else "error",
            "data": [picture_data] if "picture" in picture_data else [],
            **picture_data,
        }
    except Exception as e:
        logger.error(f"❌ Erro em get_chat_picture_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=200, content={"status": "error", "error": str(e)[:100], "data": []}
        )


# ============================================================================
# ENDPOINTS - CONTACT HISTORY (Redis Sorted Sets)
# ============================================================================


@router.get(
    "/contacts/{chat_id}/history",
    summary="💬 Histórico de Mensagens por Contato",
    description="""
    Obtém histórico de mensagens com cache Redis (Sorted Sets).

    ## ⚡ Otimizações:
    - **Fast path**: Cache Redis (~1ms)
    - **Slow path**: Fallback WAHA (~500-2000ms) com auto-caching
    - **TTL 24h**: Auto-renovação a cada acesso
    """,
    tags=["💬 Chats", "💭 Histórico"],
)
async def get_contact_history_endpoint(
    chat_id: str,
    company_id: str = Query(..., description="ID da empresa"),
    session: str = Query("default", description="Sessão WhatsApp"),
    limit: int = Query(30, ge=1, le=50, description="Max mensagens (1-50)"),
    force_refresh: bool = Query(False, description="Forçar refresh do WAHA"),
) -> Dict[str, Any]:
    """Buscar histórico com cache Redis"""
    try:
        from src.application.use_cases.get_contact_history import GetContactHistoryUseCase
        from src.infrastructure.repositories.message_cache_repository import (
            get_message_cache_repository,
        )
        from src.infrastructure.services.dependency_container import get_whatsapp_service

        message_cache = get_message_cache_repository()
        whatsapp_service = get_whatsapp_service()
        usecase = GetContactHistoryUseCase(whatsapp_service, message_cache)

        result = await usecase.execute(
            company_id=company_id,
            chat_id=chat_id,
            session=session,
            limit=limit,
            force_refresh=force_refresh,
        )

        return result

    except Exception as e:
        logger.error(f"❌ Erro em get_contact_history_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"status": "error", "error": str(e)[:200], "chat_id": chat_id, "messages": []},
        )


@router.delete(
    "/contacts/{chat_id}/history",
    summary="🗑️ Limpar Histórico",
    description="Remove histórico cacheado em Redis para um contato",
    tags=["💬 Chats", "💭 Histórico"],
)
async def delete_contact_history_endpoint(
    chat_id: str, company_id: str = Query(..., description="ID da empresa")
) -> Dict[str, Any]:
    """Limpar histórico de um contato"""
    try:
        from src.infrastructure.repositories.message_cache_repository import (
            get_message_cache_repository,
        )

        message_cache = get_message_cache_repository()
        success = await message_cache.clear_contact_history(company_id, chat_id)

        return {"status": "success" if success else "error", "chat_id": chat_id, "cleared": success}

    except Exception as e:
        logger.error(f"❌ Erro em delete_contact_history_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=500, content={"status": "error", "error": str(e)[:200], "chat_id": chat_id}
        )


@router.get(
    "/contacts/history/stats",
    summary="📊 Estatísticas do Cache de Histórico",
    description="Retorna estatísticas do Redis de histórico de mensagens",
    tags=["💬 Chats", "💭 Histórico"],
)
async def get_history_stats_endpoint(
    company_id: str = Query(None, description="ID da empresa (opcional)")
) -> Dict[str, Any]:
    """Estatísticas do cache de histórico"""
    try:
        from src.infrastructure.repositories.message_cache_repository import (
            get_message_cache_repository,
        )

        message_cache = get_message_cache_repository()
        stats = await message_cache.get_stats(company_id)

        return {"status": "success", **stats}

    except Exception as e:
        logger.error(f"❌ Erro em get_history_stats_endpoint: {str(e)}", exc_info=True)
        return JSONResponse(status_code=500, content={"status": "error", "error": str(e)[:200]})
