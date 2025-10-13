from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query
from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.infrastructure.adapters.waha_service import WAHAService
from src.infrastructure.cache.cache_factory import get_cache_service
from src.logger import get_logger

logger = get_logger("chat_controller")

router = APIRouter()

# Initialize services
whatsapp_service = WAHAService()
cache_service = get_cache_service()

# Initialize use cases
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
    GET /api/chats?sort_by=smart           # Ordenação inteligente
    GET /api/chats?sort_by=timestamp       # Mais recentes primeiro  
    GET /api/chats?sort_by=unread          # Mais não lidas primeiro
    GET /api/chats?sort_by=name&order=asc  # Alfabético A-Z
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
        example="smart"
    ), 
    order: str = Query(
        "desc",
        description="Direção da ordenação: 'asc' ou 'desc'",
        example="desc"
    )
) -> Dict[str, Any]:
    """
    Get all chats for the specified session with sorting options.
    """
    try:
        # Usar método com ordenação se parâmetros fornecidos  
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
            # Usar serviço existente para compatibilidade
            chats = await whatsapp_service.get_chats(session)
            return {
                "success": True, 
                "chats": [chat.__dict__ for chat in chats],
                "sort_by": "default",
                "order": "none"
            }
    except Exception as e:
        logger.error(f"Error in get_chats_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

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
    GET /api/vendas/chats?sort_by=smart        # Ordenação inteligente
    GET /api/suporte/chats?sort_by=unread      # Mais não lidas primeiro
    GET /api/default/chats?sort_by=name&order=asc  # Alfabético A-Z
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
        example="smart"
    ), 
    order: str = Query(
        "desc",
        description="Direção da ordenação: 'asc' ou 'desc'",
        example="desc"
    )
) -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        # Usar método com ordenação se parâmetros fornecidos  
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
            # Usar serviço existente para compatibilidade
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
async def get_chat_messages_endpoint(session: str, phone_number: str, limit: int = 100) -> Dict[str, Any]:
    """
    Get messages from a specific chat with simplified phone number format.
    
    Parameters:
    - session: WhatsApp session identifier
    - phone_number: The phone number (e.g., 5521990760676) - @c.us will be added automatically
    - limit: Maximum number of messages to return (default: 100)
    """
    try:
        # Adiciona automaticamente o @c.us ao número de telefone se não estiver presente
        if not phone_number.endswith("@c.us"):
            chat_id = f"{phone_number}@c.us"
        else:
            chat_id = phone_number
            
        messages = await whatsapp_service.get_messages(session, chat_id, limit)
        return {"success": True, "messages": messages}
    except Exception as e:
        logger.error(f"Error fetching messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/chats/pictures")
async def get_all_chat_pictures_endpoint(
    session: str = "default",
    concurrency: int = 5
) -> List[Dict[str, Any]]:
    """
    Get pictures for all chats.
    WARNING: This can generate many requests to WAHA - concurrency controls parallel requests.
    """
    try:
        return await get_all_chat_pictures.execute(session, concurrency)
    except Exception as e:
        logger.error(f"Error in get_all_chat_pictures_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/chats/{chat_id}/picture")
async def get_single_chat_picture_endpoint(
    session: str,
    chat_id: str
) -> Dict[str, Any]:
    """
    Get picture for a specific chat - for debugging purposes.
    """
    try:
        result = await whatsapp_service.get_chat_picture(session, chat_id)
        return result
    except Exception as e:
        logger.error(f"Error in get_single_chat_picture_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))