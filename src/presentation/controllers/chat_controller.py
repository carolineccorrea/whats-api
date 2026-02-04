from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query, Depends
from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger
from src.middleware.auth_middleware import get_current_active_user
from src.domain.entities.user import User

logger = get_logger("chat_controller")

router = APIRouter(dependencies=[Depends(get_current_active_user)])

whatsapp_service = WAHAService()
cache_service = get_cache_service()
get_all_chat_pictures = GetAllChatPicturesUseCase(whatsapp_service, cache_service)

@router.get("/api/chats", 
    summary="📱 Listar Todos os Chats com Ordenação",
    description="""
    Obtém a lista completa de chats abertos na sessão padrão do WhatsApp **com opções de ordenação**.
    
    ## 🔄 **Opções de Ordenação Disponíveis:**
    
    ### `sort_by` - Critério de Ordenação:
    - **`smart`** ⭐ - Ordenação inteligente (RECOMENDADO):
      - Chats fixados primeiro
      - Chats não arquivados
      - Mais mensagens não lidas
      - Mais recentes
    - **`timestamp`** - Por última atividade (mais recente primeiro)
    - **`unread`** - Por mensagens não lidas (mais não lidas primeiro)  
    - **`name`** - Por nome alfabético
    - **`pinned`** - Chats fixados primeiro
    
    ### `order` - Direção da Ordenação:
    - **`desc`** - Decrescente (padrão)
    - **`asc`** - Crescente
    
    ## 📋 **Exemplos de Uso:**
    ```
    GET /api/chats?sort_by=smart
    GET /api/chats?sort_by=timestamp
    GET /api/chats?sort_by=unread
    GET /api/chats?sort_by=name&order=asc
    ```
    
    ## 📤 **Resposta Enriquecida:**
    - Dados completos dos chats (nome, tipo, contadores)
    - Informações da última mensagem
    - Status de fixado, arquivado, silenciado
    - Contagem de mensagens não lidas
    """,
    response_description="Lista de chats ordenada com dados completos",
    tags=["💬 Gestão de Chats", "🆕 Novos Recursos"])
async def get_chats_endpoint(
    session: str = "default", 
    sort_by: Optional[str] = Query(
        None,
        description="Critério de ordenação: 'smart', 'timestamp', 'unread', 'name', 'pinned'",
        examples={"default": {"value": "smart"}}
    ), 
    order: str = Query(
        "desc",
        description="Direção da ordenação: 'asc' ou 'desc'",
        examples={"default": {"value": "desc"}}
    ),
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get all chats for the specified session with sorting options.
    """
    try:
        if sort_by:
            chats = await whatsapp_service.get_chats_detailed(session, sort_by, order)
            logger.info(f"Retrieved {len(chats)} chats for session {session} sorted by {sort_by} ({order})")
            return {
                "status": "success",
                "data": chats,
                "message": f"Chats retrieved successfully for session {session}",
                "count": len(chats),
                "sort_by": sort_by,
                "order": order
            }
        else:
            chats = await whatsapp_service.get_chats(session)
            return {
                "success": True, 
                "chats": [chat.__dict__ for chat in chats],
                "sort_by": "default",
                "order": "none"
            }
    except Exception as e:
        logger.error(f"Error in get_chats_endpoint: {str(e)}", exc_info=True)
        error_msg = str(e)
        
        # Verificar se é erro de store não habilitado
        if "Enable NOWEB store" in error_msg or "store" in error_msg.lower():
            logger.error(f"⚠️ NOWEB store não está habilitado. Reinicie a sessão com store enabled.")
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=400,
                content={
                    "error": "Store não habilitado",
                    "message": "NOWEB store não está habilitado. Reinicie a sessão com store habilitado.",
                    "details": error_msg
                }
            )
        
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "error": "Erro interno do servidor",
                "message": "Não foi possível recuperar a lista de chats. Tentando novamente...",
                "details": error_msg[:200]
            }
        )

@router.get("/api/{session}/chats", 
    summary="📱 Listar Chats por Sessão com Ordenação",
    description="""
    Obtém todos os chats ativos de uma sessão específica do WhatsApp **com opções de ordenação**.
    
    **Parâmetros:**
    - `session`: Nome da sessão WhatsApp (ex: 'default', 'vendas', 'suporte')
    
    ## 🔄 **Opções de Ordenação Disponíveis:**
    
    ### `sort_by` - Critério de Ordenação:
    - **`smart`** ⭐ - Ordenação inteligente (RECOMENDADO)
    - **`timestamp`** - Por última atividade  
    - **`unread`** - Por mensagens não lidas
    - **`name`** - Por nome alfabético
    - **`pinned`** - Chats fixados primeiro
    
    ### `order` - Direção:
    - **`desc`** - Decrescente (padrão)
    - **`asc`** - Crescente
    
    ## 📋 **Exemplos:**
    ```
    GET /api/vendas/chats?sort_by=smart
    GET /api/suporte/chats?sort_by=unread
    GET /api/default/chats?sort_by=name&order=asc
    ```
    
    **Casos de Uso:**
    - Múltiplas contas WhatsApp Business ordenadas
    - Separação por departamentos com priorização
    - Isolamento de conversas por contexto com relevância
    """,
    response_description="Lista de chats da sessão específica ordenada",
    tags=["💬 Gestão de Chats", "🆕 Novos Recursos"])
async def get_session_chats_endpoint(
    session: str, 
    sort_by: Optional[str] = Query(
        None,
        description="Critério de ordenação: 'smart', 'timestamp', 'unread', 'name', 'pinned'",
        examples={"default": {"value": "smart"}}
    ), 
    order: str = Query(
        "desc",
        description="Direção da ordenação: 'asc' ou 'desc'",
        examples={"default": {"value": "desc"}}
    ),
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        if sort_by:
            chats = await whatsapp_service.get_chats_detailed(session, sort_by, order)
            logger.info(f"Retrieved {len(chats)} chats for session {session} sorted by {sort_by} ({order})")
            return {
                "status": "success",
                "data": chats,
                "message": f"Chats retrieved successfully for session {session}",
                "count": len(chats),
                "session": session,
                "sort_by": sort_by,
                "order": order
            }
        else:
            chats = await whatsapp_service.get_chats(session)
            return {
                "success": True, 
                "chats": [chat.__dict__ for chat in chats],
                "session": session,
                "sort_by": "default",
                "order": "none"
            }
    except Exception as e:
        logger.error(f"Error in get_session_chats_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/messages/{phone_number}", 
    summary="💬 Obter Mensagens do Chat - SIMPLIFICADO! 🆕", 
    description="""
    **🎉 NOVO ENDPOINT SIMPLIFICADO!** Obtém o histórico de mensagens de um chat específico.
    
    ## 📲 **Formato Simplificado (Recomendado)**
    Agora você pode usar apenas o número de telefone, sem precisar adicionar `@c.us`:
    ```
    GET /api/default/messages/5521990760676?limit=50
    ```
    
    ## 🔄 **Compatibilidade com Formato Antigo**  
    O formato antigo ainda funciona para não quebrar integrações existentes:
    ```
    GET /api/default/messages/5521990760676@c.us?limit=50
    ```
    
    ## 📋 **Parâmetros**
    - `session`: Identificador da sessão WhatsApp (ex: 'default', 'vendas')
    - `phone_number`: Número do telefone (ex: '5521990760676') - **SEM @c.us**
    - `limit`: Quantidade máxima de mensagens (padrão: 100, máximo recomendado: 1000)
    
    ## 📤 **Resposta**
    ```json
    {
      "success": true, 
      "messages": [
        {
          "id": "messageId123",
          "timestamp": 1697184000,
          "from": "5521990760676@c.us",
          "fromMe": false,
          "body": "Olá! Como posso ajudar?",
          "type": "chat"
        }
      ]
    }
    ```
    
    ## 🎯 **Casos de Uso**
    - Histórico completo de conversas
    - Backup de mensagens importantes  
    - Análise de conversas para IA/ML
    - Integração com sistemas de CRM
    - Auditoria e compliance
    """,
    response_description="Lista de mensagens do chat com metadados completos",
    tags=["💬 Gestão de Chats", "🆕 Novos Recursos"])
async def get_chat_messages_endpoint(session: str, phone_number: str, limit: int = 100, current_user: User = Depends(get_current_active_user)) -> Dict[str, Any]:
    """
    Get messages from a specific chat with simplified phone number format.
    
    Parameters:
    - session: WhatsApp session identifier
    - phone_number: The phone number (e.g., 5521990760676) - @c.us will be added automatically
    - limit: Maximum number of messages to return (default: 100)
    """
    # Validação do parâmetro phone_number
    # Aceita ambos os formatos: apenas números (5511999999999) ou com @c.us (5511999999999@c.us)
    if "@c.us" in phone_number:
        # Formato completo já enviado
        chat_id = phone_number
        phone_part = phone_number.replace("@c.us", "")
    else:
        phone_part = phone_number
        chat_id = f"{phone_number}@c.us"
    
    # Validar que a parte do telefone contém apenas dígitos
    if "-" in phone_part or not phone_part.isdigit():
        logger.warning(f"Formato de chat_id inválido: {phone_number}")
        raise HTTPException(
            status_code=400,
            detail="O formato do número do chat está inválido. Por favor, envie apenas o número do telefone sem hífen ou caracteres extras. Exemplo: 5511999999999."
        )

    try:
        # Flag para ativar/desativar cache (query param)
        from fastapi import Request
        import inspect
        request = None
        for frame in inspect.stack():
            if "request" in frame.frame.f_locals:
                request = frame.frame.f_locals["request"]
                break
        cache_enabled = True
        if request:
            cache_enabled = request.query_params.get("cache_enabled", "true").lower() == "true"

        cache_key = f"messages:{session}:{chat_id}:{limit}"
        cache_service = get_cache_service()
        messages = None
        if cache_enabled:
            messages = await cache_service.get(cache_key)
            if messages:
                logger.info(f"✅ Cache HIT para histórico de mensagens: {cache_key}")
                return {"success": True, "messages": messages}
            else:
                logger.info(f"❌ Cache MISS para histórico de mensagens: {cache_key}")

        # Busca da fonte (WAHA)
        messages = await whatsapp_service.get_messages(session, chat_id, limit)
        if cache_enabled and messages:
            await cache_service.set(cache_key, messages, 300)  # TTL 5 minutos
            logger.info(f"✅ Histórico de mensagens cacheado: {cache_key}")
        return {"success": True, "messages": messages}
    except Exception as e:
        logger.error(f"Error fetching messages: {e}")
        # Log completo do erro para debug (sem expor ao cliente)
        logger.debug(f"Stack trace completo: {e}", exc_info=True)
        
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "Não foi possível buscar as mensagens do chat",
                "message": "Ocorreu um erro ao tentar recuperar as mensagens. Por favor, verifique se o chat existe e tente novamente."
            }
        )

@router.get("/api/{session}/chats/pictures")
async def get_all_chat_pictures_endpoint(
    session: str,
    concurrency: int = Query(10, description="Número de requisições paralelas"),
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get pictures for all chats in the session.
    """
    try:
        return await get_all_chat_pictures.execute(session, concurrency)
    except Exception as e:
        logger.error(f"Error in get_all_chat_pictures_endpoint: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "Não foi possível buscar as fotos dos chats",
                "message": "Ocorreu um erro ao tentar recuperar as fotos. Por favor, tente novamente."
            }
        )

@router.get("/api/{session}/chats/{chat_id}/picture")
async def get_single_chat_picture_endpoint(
    session: str,
    chat_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get picture for a specific chat - for debugging purposes.
    """
    try:
        result = await whatsapp_service.get_chat_picture(session, chat_id)
        return result
    except Exception as e:
        logger.error(f"Error in get_single_chat_picture_endpoint: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": "Não foi possível buscar a foto do chat",
                "message": "Ocorreu um erro ao tentar recuperar a foto. Por favor, tente novamente."
            }
        )