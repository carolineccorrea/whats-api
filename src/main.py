from fastapi import FastAPI, Request, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse
from src import config
import httpx
import json
import logging
import os
from typing import Optional, Dict, Any
import re
from src.websocket import manager

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="WPP API - WAHA Proxy",
    description="Proxy API para WhatsApp via WAHA (WhatsApp HTTP API) - Expondo principais endpoints do WAHA",
    version="0.1.0"
)


@app.on_event("startup")
async def startup_event():
    """Logar todas as variáveis de ambiente na inicialização (valores completos)."""
    logger.info("Aplicação iniciando. Registrando todas as variáveis de ambiente (valores completos).")

    for k in sorted(os.environ.keys()):
        v = os.environ.get(k, "")
        logger.info(f"ENV {k}={v}")


# Sessão simples por usuário
user_sessions = {}

# Cliente HTTP para WAHA
# Criamos uma função para obter um cliente HTTP fresco para cada requisição
# para evitar problemas com event loop closed
async def get_waha_client():
    return httpx.AsyncClient(
        base_url=config.WAHA_BASE_URL,
        headers={"X-Api-Key": config.WAHA_API_KEY} if config.WAHA_API_KEY else {},
        timeout=30.0
    )


async def proxy_request(method: str, endpoint: str, data: Optional[Dict[str, Any]] = None, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Função genérica para fazer proxy de requisições para o WAHA"""
    try:
        # A API WAHA requer um nome de sessão para endpoints específicos
        # De acordo com a documentação, o parâmetro session deve ser enviado no corpo da requisição
        if data is None:
            data = {}
            
        # Adicionar o parâmetro session ao payload se não estiver presente
        # e se não for um endpoint de gerenciamento de sessões
        if (endpoint.startswith("/api/") and 
            not endpoint.startswith("/api/sessions") and 
            "session" not in data):
            data["session"] = "default"
            logger.info(f"Adicionado parâmetro session=default ao payload")
            
        # Para endpoints GET, adicionar session como parâmetro de query se não estiver presente
        if method.upper() == "GET" and params is None:
            params = {}
        
        if method.upper() == "GET" and params is not None and "session" not in params:
            if not endpoint.startswith("/api/sessions") and not endpoint == "/api/ping":
                params["session"] = "default"
                logger.info(f"Adicionado parâmetro session=default aos query params")
            
        logger.info(f"Endpoint: {endpoint}")
        logger.info(f"Payload: {data}")
        logger.info(f"Params: {params}")
            
        url = f"{config.WAHA_BASE_URL}{endpoint}"
        logger.info(f"Final URL: {url}")

        # Preparar headers
        headers = {"X-Api-Key": config.WAHA_API_KEY} if config.WAHA_API_KEY else {}
        
        # Obter um cliente HTTP fresco para cada requisição
        client = await get_waha_client()

        if method.upper() == "GET":
            response = await client.get(url, params=params, headers=headers)
        elif method.upper() == "POST":
            response = await client.post(url, json=data, params=params, headers=headers)
        elif method.upper() == "PUT":
            response = await client.put(url, json=data, params=params, headers=headers)
        elif method.upper() == "DELETE":
            response = await client.delete(url, params=params, headers=headers)
        else:
            await client.aclose()
            raise HTTPException(status_code=405, detail=f"Método {method} não suportado")

        # Verificar se a resposta é bem-sucedida
        response.raise_for_status()

        # Tentar parsear como JSON, se não conseguir, retornar como texto
        try:
            result = response.json()
        except:
            result = {"result": response.text}
        
        # Fechar o cliente HTTP
        await client.aclose()
        return result

    except httpx.HTTPStatusError as e:
        logger.error(f"Erro HTTP no proxy {method} {endpoint}: {e.response.status_code} - {e.response.text}")
        if 'client' in locals():
            await client.aclose()
        raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        logger.error(f"Erro no proxy {method} {endpoint}: {e}")
        logger.error(f"Traceback: {error_traceback}")
        if 'client' in locals():
            await client.aclose()
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")


async def send_waha_message(chat_id: str, message: str) -> dict:
    """Envia mensagem via WAHA"""
    try:
        payload = {
            "chatId": chat_id,
            "text": message,
            "session": "default"
        }

        # Usar a função proxy_request para enviar a mensagem
        return await proxy_request("POST", "/api/sendText", payload)
    except Exception as e:
        logger.error(f"Erro ao enviar mensagem WAHA: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao enviar mensagem: {str(e)}")


# ========== ENDPOINTS DE ENVIO (PROXY PARA WAHA) ==========

@app.post("/api/sendText")
async def proxy_send_text(request: Request):
    """Enviar mensagem de texto"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendText", data)


@app.post("/api/sendImage")
async def proxy_send_image(request: Request):
    """Enviar imagem"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendImage", data)


@app.post("/api/sendFile")
async def proxy_send_file(request: Request):
    """Enviar arquivo"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendFile", data)


@app.post("/api/sendVoice")
async def proxy_send_voice(request: Request):
    """Enviar mensagem de voz"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendVoice", data)


@app.post("/api/sendVideo")
async def proxy_send_video(request: Request):
    """Enviar vídeo"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendVideo", data)


@app.post("/api/sendLocation")
async def proxy_send_location(request: Request):
    """Enviar localização"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendLocation", data)


@app.post("/api/sendContact")
async def proxy_send_contact(request: Request):
    """Enviar contato"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendContact", data)


@app.post("/api/sendLink")
async def proxy_send_link(request: Request):
    """Enviar link"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendLink", data)


@app.post("/api/sendButtons")
async def proxy_send_buttons(request: Request):
    """Enviar mensagem com botões (interativa)"""
    try:
        data = await request.json()
        logger.info(f"Payload original recebido: {data}")
        
        # Verifique se o formato do payload está correto
        if not data.get("chatId"):
            return JSONResponse(status_code=400, content={"error": "chatId é obrigatório"})
        
        if not data.get("body") and not data.get("message"):
            return JSONResponse(status_code=400, content={"error": "body ou message é obrigatório"})
            
        # Criar uma mensagem simples de texto em vez de usar botões
        # Isso é uma solução temporária até resolver o problema com os botões
        text_message = data.get("body", "") or data.get("message", "")
        
        # Adicionar os textos dos botões como opções na mensagem
        buttons_list = data.get("buttons", [])
        if buttons_list and isinstance(buttons_list, list):
            text_message += "\n\nOpções disponíveis:"
            for idx, button in enumerate(buttons_list):
                button_text = ""
                if isinstance(button, dict) and "text" in button:
                    button_text = str(button["text"])
                elif button is not None:
                    button_text = str(button)
                    
                if button_text:
                    text_message += f"\n{idx + 1}. {button_text}"
        
        # Criar payload para mensagem de texto simples
        text_payload = {
            "chatId": data.get("chatId"),
            "text": text_message
        }
        
        logger.info(f"Enviando como mensagem de texto: {text_payload}")
        
        try:
            # Enviar como mensagem de texto normal em vez de botões
            result = await proxy_request("POST", "/api/sendText", text_payload)
            logger.info(f"Resposta do WAHA: {result}")
            return result
        except HTTPException as e:
            logger.error(f"Erro na requisição para o WAHA: {e.detail}")
            return JSONResponse(status_code=e.status_code, content={"error": e.detail})
            
    except Exception as e:
        logger.error(f"Erro ao processar botões: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return JSONResponse(status_code=500, content={"error": f"Erro ao processar botões: {str(e)}"})


@app.post("/api/sendList")
async def proxy_send_list(request: Request):
    """Enviar mensagem com lista (interativa)"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendList", data)


@app.post("/api/send/buttons/reply")
async def proxy_send_buttons_reply(request: Request):
    """Responder a uma mensagem com botões"""
    data = await request.json()
    return await proxy_request("POST", "/api/send/buttons/reply", data)


@app.post("/api/sendPoll")
async def proxy_send_poll(request: Request):
    """Enviar enquete com opções"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendPoll", data)


@app.post("/api/sendPollVote")
async def proxy_send_poll_vote(request: Request):
    """Votar em uma enquete"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendPollVote", data)


@app.put("/api/reaction")
async def proxy_reaction(request: Request):
    """Reagir a uma mensagem com emoji"""
    data = await request.json()
    return await proxy_request("PUT", "/api/reaction", data)


@app.put("/api/star")
async def proxy_star_message(request: Request):
    """Favoritar/desfavoritar uma mensagem"""
    data = await request.json()
    return await proxy_request("PUT", "/api/star", data)


@app.post("/api/sendSeen")
async def proxy_send_seen(request: Request):
    """Marcar mensagem como vista"""
    data = await request.json()
    return await proxy_request("POST", "/api/sendSeen", data)


@app.post("/api/startTyping")
async def proxy_start_typing(request: Request):
    """Iniciar digitação"""
    data = await request.json()
    return await proxy_request("POST", "/api/startTyping", data)


@app.post("/api/stopTyping")
async def proxy_stop_typing(request: Request):
    """Parar digitação"""
    data = await request.json()
    return await proxy_request("POST", "/api/stopTyping", data)


# ========== ENDPOINTS DE GESTÃO DE CHATS ==========

@app.get("/api/chats")
async def proxy_get_chats(session: str = "default", limit: Optional[int] = None, offset: Optional[int] = None):
    """Listar chats"""
    params = {}
    if limit:
        params["limit"] = limit
    if offset:
        params["offset"] = offset
    # Encaminhar para o WAHA incluindo o session no path (ex: /api/default/chats)
    return await proxy_request("GET", f"/api/{session}/chats", params=params)


@app.get("/api/{session}/chats")
async def proxy_get_chats_alias(session: str, limit: Optional[int] = None, offset: Optional[int] = None):
    """Alias compatível com WAHA: /api/{session}/chats"""
    return await proxy_get_chats(session=session, limit=limit, offset=offset)


@app.get("/api/{session}/chats/{chat_id}/messages")
async def proxy_get_chat_messages_alias(session: str, chat_id: str, limit: Optional[int] = None, offset: Optional[int] = None):
    """Alias compatível com WAHA: /api/{session}/chats/{chatId}/messages -> usa /api/messages?chat_id=..."""
    # Reutiliza a função existente que espera chat_id como query param
    return await proxy_get_messages(chat_id=chat_id, limit=limit, offset=offset)


@app.get("/api/messages")
async def proxy_get_messages(chat_id: str, limit: Optional[int] = None, offset: Optional[int] = None):
    """Obter mensagens de um chat"""
    params = {"chatId": chat_id}
    if limit:
        params["limit"] = limit
    if offset:
        params["offset"] = offset
    return await proxy_request("GET", "/api/messages", params=params)


@app.get("/api/checkNumberStatus")
async def proxy_check_number_status(phone: str):
    """Verificar status de um número de telefone"""
    params = {
        "phone": phone,
        "session": "default"
    }
    return await proxy_request("GET", "/api/checkNumberStatus", params=params)


@app.get("/api/screenshot")
async def proxy_get_screenshot(chat_id: Optional[str] = None):
    """Obter screenshot do WhatsApp ou de um chat específico"""
    params = {}
    if chat_id:
        params["chatId"] = chat_id
    return await proxy_request("GET", "/api/screenshot", params=params)


# ========== ENDPOINTS DE GESTÃO DE SESSÃO ==========

@app.post("/api/sessions")
async def proxy_create_session(request: Request):
    """Criar uma nova sessão no WAHA"""
    data = await request.json()
    return await proxy_request("POST", "/api/sessions", data)

@app.get("/api/sessions")
async def proxy_get_sessions():
    """Listar todas as sessões do WAHA"""
    return await proxy_request("GET", "/api/sessions")

@app.post("/api/sessions/{session_name}/start")
async def proxy_start_specific_session(session_name: str):
    """Iniciar uma sessão específica no WAHA"""
    return await proxy_request("POST", f"/api/sessions/{session_name}/start")
    
@app.get("/api/sessions/{session_name}/qr")
async def proxy_get_session_qr(session_name: str):
    """Obter o código QR para autenticar uma sessão específica"""
    # Na API WAHA, o QR code está disponível na resposta da API de status da sessão
    response = await proxy_request("GET", f"/api/sessions/{session_name}")
    
    if response.get("status") == "SCAN_QR_CODE":
        # Verificar se o QR code está disponível na resposta
        if "qrcode" in response:
            return {"qrcode": response["qrcode"]}
        else:
            return {"message": "QR code não disponível. Verifique o status da sessão."}
    else:
        return {"message": f"Sessão não está no estado de escaneamento de QR code. Estado atual: {response.get('status')}"}

@app.get("/api/status")
async def proxy_get_status():
    """Obter status da sessão WAHA"""
    return await proxy_request("GET", "/api/status")


@app.post("/api/start")
async def proxy_start_session(request: Request):
    """Iniciar sessão WAHA"""
    data = await request.json()
    return await proxy_request("POST", "/api/start", data)


@app.post("/api/stop")
async def proxy_stop_session():
    """Parar sessão WAHA"""
    return await proxy_request("POST", "/api/stop")


@app.get("/api/ping")
async def proxy_ping():
    """Verificar se WAHA está respondendo"""
    try:
        # O endpoint /ping do WAHA não requer session
        client = await get_waha_client()
        url = f"{config.WAHA_BASE_URL}/ping"  # Endpoint correto é /ping, não /api/ping
        headers = {"X-Api-Key": config.WAHA_API_KEY} if config.WAHA_API_KEY else {}
        
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        
        try:
            result = response.json()
        except:
            result = {"result": response.text}
        
        await client.aclose()
        return result
    except Exception as e:
        logger.error(f"Erro ao fazer ping para WAHA: {e}")
        raise HTTPException(status_code=500, detail=f"Erro ao fazer ping: {str(e)}")


# ========== ENDPOINTS LEGACY DO BROKER ==========

@app.post("/webhook")
async def receive_message(request: Request):
    """
    Webhook para receber eventos do WhatsApp via WAHA (ex: novas mensagens).
    Os eventos recebidos são transmitidos para todos os clientes WebSocket conectados.
    """
    try:
        data = await request.json()
        logger.info(f"Evento recebido no webhook: {data}")

        # Transmitir o evento para todos os clientes WebSocket conectados
        await manager.broadcast_json(data)

        # Lógica de chatbot legada (pode ser removida ou adaptada)
        event_type = data.get("event")
        if event_type == "message":
            chat_id = data.get("chatId")
            sender = data.get("from")
            body = data.get("body", "").strip().lower()

            if not chat_id or not sender:
                return JSONResponse(content={"status": "invalid_data"})

            etapa = user_sessions.get(chat_id, "inicio")

            if etapa == "inicio":
                await send_waha_message(
                    chat_id,
                    "Olá! Como você está se sentindo hoje?\n\nResponda com 'bem' ou 'mal'"
                )
                user_sessions[chat_id] = "sentimento"
            
            elif etapa == "sentimento":
                if body == "bem":
                    resposta = "Ótimo! Estamos felizes que esteja bem.\nDe 1 a 10, como avalia o atendimento?"
                    user_sessions[chat_id] = "avaliacao"
                elif body == "mal":
                    resposta = "Poxa que pena! Irei te encaminhar agora.\nDe 1 a 10, como avalia o atendimento?"
                    user_sessions[chat_id] = "avaliacao"
                else:
                    resposta = "Por favor, responda apenas com 'bem' ou 'mal'."
                await send_waha_message(chat_id, resposta)

            elif etapa == "avaliacao":
                if body.isdigit() and 1 <= int(body) <= 10:
                    resposta = "Chat finalizado. Obrigado pela sua resposta!"
                    user_sessions.pop(chat_id, None)
                else:
                    resposta = "Por favor, envie um número de 1 a 10."
                await send_waha_message(chat_id, resposta)

        return JSONResponse(content={"status": "ok", "message": "Event received and broadcasted"})

    except Exception as e:
        logger.error(f"Erro no webhook: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/send-message")
async def send_message(chat_id: str, message: str):
    """Endpoint para enviar mensagens manualmente"""
    result = await send_waha_message(chat_id, message)
    return {"status": "sent", "data": result}


@app.get("/sessions")
async def get_sessions():
    """Retorna sessões ativas"""
    return {"sessions": user_sessions}


@app.delete("/sessions/{chat_id}")
async def clear_session(chat_id: str):
    """Limpa sessão de um usuário"""
    user_sessions.pop(chat_id, None)
    return {"status": "cleared"}


async def shutdown_event():
    """Função de limpeza ao encerrar a aplicação"""
    logger.info("Aplicação sendo encerrada")


# ========== ENDPOINT DE WEBSOCKET ==========

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket, client_id)
    logger.info(f"Cliente WebSocket '{client_id}' conectado.")
    try:
        while True:
            # Manter a conexão aberta para receber mensagens, se necessário
            data = await websocket.receive_text()
            # Lógica para tratar mensagens recebidas do cliente (chatbot-api, dashboard)
            logger.info(f"Mensagem recebida do cliente '{client_id}': {data}")
            # Exemplo: ecoar a mensagem de volta para o cliente
            await manager.send_personal_message(f"Mensagem recebida: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"Cliente WebSocket '{client_id}' desconectado.")
