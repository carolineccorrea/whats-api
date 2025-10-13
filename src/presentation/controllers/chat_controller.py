from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException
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
    summary="📱 Listar Todos os Chats",
    description="""
    Obtém a lista completa de chats abertos na sessão padrão do WhatsApp.
    
    **Retorna:**
    - Lista de todos os chats ativos
    - Informações básicas de cada chat (ID, nome, tipo)
    - Status de sucesso da operação
    
    **Casos de Uso:**
    - Dashboard principal com lista de conversas
    - Sincronização inicial de chats
    - Monitoramento de atividade geral
    """,
    response_description="Lista de chats com informações básicas",
    tags=["💬 Gestão de Chats"])
async def get_chats_endpoint(session: str = "default") -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        # Verifica o status da sessão antes de tentar obter os chats
        try:
            chats = await whatsapp_service.get_chats(session)
            return {"success": True, "chats": [chat.__dict__ for chat in chats]}
        except Exception as internal_err:
            logger.error(f"Error fetching chats: {internal_err}")
            # Retorna uma lista vazia em vez de falhar completamente
            return {"success": True, "chats": [], "warning": "Could not fetch chats, session may be initializing"}
    except Exception as e:
        logger.error(f"Error in get_chats_endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/{session}/chats", 
    summary="📱 Listar Chats por Sessão",
    description="""
    Obtém todos os chats ativos de uma sessão específica do WhatsApp.
    
    **Parâmetros:**
    - `session`: Nome da sessão WhatsApp (ex: 'default', 'vendas', 'suporte')
    
    **Retorna:**
    - Lista de chats da sessão especificada
    - Informações detalhadas de cada conversa
    - Metadados da sessão
    
    **Casos de Uso:**
    - Múltiplas contas WhatsApp Business  
    - Separação por departamentos
    - Isolamento de conversas por contexto
    """,
    response_description="Lista de chats da sessão específica",
    tags=["💬 Gestão de Chats"])
async def get_session_chats_endpoint(session: str) -> Dict[str, Any]:
    """
    Get all chats for the specified session.
    """
    try:
        # Verifica o status da sessão antes de tentar obter os chats
        try:
            chats = await whatsapp_service.get_chats(session)
            return {"success": True, "chats": [chat.__dict__ for chat in chats]}
        except Exception as internal_err:
            logger.error(f"Error fetching chats: {internal_err}")
            # Retorna uma lista vazia em vez de falhar completamente
            return {"success": True, "chats": [], "warning": "Could not fetch chats, session may be initializing"}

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