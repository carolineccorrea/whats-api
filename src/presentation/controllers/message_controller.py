import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from src.application.use_cases.send_message import SendMessageUseCase
from src.domain.entities.user import User
from src.infrastructure.services.dependency_container import get_send_message_usecase
from src.middleware.auth_middleware import get_current_active_user

logger = logging.getLogger(__name__)

router = APIRouter(tags=["📤 Envio de Mensagens"], dependencies=[Depends(get_current_active_user)])

# Removido instanciação direta - usar injeção de dependência


@router.post(
    "/sendText",
    summary="💬 Enviar Mensagem de Texto",
    description="""
    Envia uma mensagem de texto simples para um contato específico.

    ## 📋 **Payload Exemplo**
    ```json
    {
      "session": "default",
      "chatId": "5521990760676@c.us",
      "text": "Olá! Como posso ajudar você hoje?"
    }
    ```

    ## 📤 **Resposta de Sucesso**
    ```json
    {
      "success": true,
      "id": "message_id_12345",
      "timestamp": 1697184000
    }
    ```

    ## ⚠️ **Observações Importantes**
    - O `chatId` deve incluir `@c.us` para contatos individuais
    - Para grupos, use o formato: `groupId@g.us`
    - Mensagens são enviadas de forma assíncrona
    - Verifique o status via webhook para confirmação de entrega
    """,
    response_description="Confirmação do envio com ID da mensagem",
)
async def send_text(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send text message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")
    text = data.get("text")

    if not chat_id or not text:
        raise HTTPException(status_code=400, detail="chatId and text are required")

    return await usecase.send_text(session, chat_id, text)


@router.post(
    "/sendImage",
    summary="🖼️ Enviar Imagem",
    description="""
    Envia uma imagem para um contato usando URL pública da imagem.

    ## 📋 **Payload Exemplo**
    ```json
    {
      "session": "default",
      "chatId": "5521990760676@c.us",
      "url": "https://example.com/image.jpg",
      "caption": "Confira esta imagem!"
    }
    ```

    ## 📸 **Formatos Suportados**
    - JPEG (.jpg, .jpeg)
    - PNG (.png)
    - GIF (.gif)
    - WebP (.webp)

    ## ⚠️ **Requisitos**
    - URL deve ser publicamente acessível
    - Tamanho máximo: 16MB (recomendado: <5MB)
    - Resolução máxima: 4096x4096px
    """,
    response_description="Confirmação do envio da imagem",
)
async def send_image(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send image message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await usecase.send_image(session, chat_id, data)


@router.post("/sendFile")
async def send_file(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send file"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await usecase.send_file(session, chat_id, data)


@router.post("/sendVoice")
async def send_voice(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send voice message"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await usecase.send_voice(session, chat_id, data)


@router.post("/sendVideo")
async def send_video(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send video"""
    data = await request.json()
    session = data.get("session", "default")
    chat_id = data.get("chatId")

    if not chat_id:
        raise HTTPException(status_code=400, detail="chatId is required")

    return await usecase.send_video(session, chat_id, data)


@router.post("/sendLocation")
async def send_location(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send location"""
    data = await request.json()
    session = data.get("session", "default")

    return await usecase.send_location(session, data)


@router.post("/sendContact")
async def send_contact(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send contact"""
    data = await request.json()
    session = data.get("session", "default")

    return await usecase.send_contact(session, data)


@router.post("/sendLink")
async def send_link(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send link"""
    data = await request.json()
    session = data.get("session", "default")

    return await usecase.send_link(session, data)


@router.post("/sendButtons")
async def send_buttons(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send message with buttons (interactive)"""
    data = await request.json()
    session = data.get("session", "default")

    logger.info(f"Original payload received: {data}")
    return await usecase.send_buttons(session, data)


@router.post("/sendList")
async def send_list(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    usecase: SendMessageUseCase = Depends(get_send_message_usecase),
):
    """Send message with list (interactive)"""
    data = await request.json()
    session = data.get("session", "default")

    return await usecase.send_list(session, data)
