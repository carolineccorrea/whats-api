from typing import List, Dict, Any
import httpx
import base64
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.domain.entities.chat import Chat
from src.infrastructure.adapters.waha_client import WAHAClient
from src.logger import get_logger

logger = get_logger("waha_service")

class WAHAService(IWhatsAppService):
    def __init__(self):
        self.client = WAHAClient()

    async def get_chats(self, session: str) -> List[Chat]:
        try:
            # Log para facilitar a depuração
            logger.info(f"Buscando chats para sessão: {session}")
            
            response = await self.client.request("GET", f"/api/{session}/chats")
            
            # Validar e processar o resultado
            if not isinstance(response, list):
                logger.warning(f"Resposta inesperada ao buscar chats: {type(response)}")
                if isinstance(response, dict) and "error" in response:
                    logger.error(f"Erro da API WAHA: {response['error']}")
                    raise ValueError(f"API WAHA error: {response['error']}")
                return []
            
            # Log para mostrar quantos chats foram retornados
            logger.info(f"Encontrados {len(response)} chats para sessão {session}")
            
            return [
                Chat(
                    id=str(chat["id"]),
                    name=chat.get("name"),
                )
                for chat in response
                if isinstance(chat, dict) and "id" in chat
            ]
        except Exception as e:
            logger.error(f"Erro ao buscar chats: {str(e)}")
            # Re-lançar a exceção para ser tratada pelo controlador
            raise

    async def get_messages(self, session: str, chat_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            logger.info(f"Buscando mensagens do chat {chat_id} para sessão {session}")
            response = await self.client.request("GET", f"/api/{session}/chats/{chat_id}/messages", params={"limit": limit})
            
            if not isinstance(response, list):
                logger.warning(f"Resposta inesperada ao buscar mensagens: {type(response)}")
                if isinstance(response, dict) and "error" in response:
                    logger.error(f"Erro da API WAHA: {response['error']}")
                    raise ValueError(f"API WAHA error: {response['error']}")
                return []
            
            logger.info(f"Encontradas {len(response)} mensagens para o chat {chat_id}")
            return response
        except Exception as e:
            logger.error(f"Erro ao buscar mensagens: {str(e)}")
            raise

    async def get_chat_picture(self, session: str, chat_id: str) -> Dict[str, Any]:
        try:
            logger.info("="*50)
            logger.info(f"📱 BUSCANDO FOTO DO CHAT: {chat_id}")
            logger.info("="*50)

            # Fazendo a requisição
            logger.info(f"➡️ Fazendo requisição para API WAHA...")
            response = await self.client.request(
                "GET",
                f"/api/{session}/chats/{chat_id}/picture",
                raw_response=True
            )
            
            # Log detalhado da resposta
            logger.info(f"📥 RESPOSTA RECEBIDA:")
            logger.info(f"   Status: {response.status_code}")
            logger.info(f"   Headers: {dict(response.headers)}")
            
            # Analisa o status code
            if response.status_code == 404:
                logger.warning(f"🚫 Chat {chat_id} não encontrado ou sem foto (404)")
                return {"chatId": chat_id, "error": "No picture available"}
            elif response.status_code == 403:
                logger.warning(f"🚫 Acesso negado para chat {chat_id} (403)")
                return {"chatId": chat_id, "error": "Access denied"}
            elif response.status_code != 200:
                logger.error(f"❌ Status inesperado: {response.status_code}")
                try:
                    error_body = response.text[:500]
                    logger.error(f"   Corpo da resposta: {error_body}")
                except:
                    pass
                return {"chatId": chat_id, "error": f"HTTP {response.status_code}"}

            # Status 200 - Analisa o conteúdo
            content_type = response.headers.get('content-type', '').lower()
            content_length = len(response.content) if response.content else 0
            
            logger.info(f"📊 ANÁLISE DO CONTEÚDO:")
            logger.info(f"   Content-Type: {content_type}")
            logger.info(f"   Content-Length: {content_length} bytes")
            
            if content_length == 0:
                logger.warning("❌ Resposta vazia")
                return {"chatId": chat_id, "error": "Empty response"}
            
            # Log dos primeiros bytes para debug
            preview = ' '.join(f'{b:02x}' for b in response.content[:32])
            logger.info(f"   Primeiros bytes: {preview}")
            
            # Detecta formato de imagem pelos magic bytes
            is_image = False
            image_type = None
            
            if response.content.startswith(b'\xff\xd8\xff'):
                is_image = True
                image_type = "JPEG"
            elif response.content.startswith(b'\x89PNG'):
                is_image = True
                image_type = "PNG"
            elif response.content.startswith(b'GIF'):
                is_image = True
                image_type = "GIF"
            elif response.content.startswith(b'RIFF') and b'WEBP' in response.content[:12]:
                is_image = True
                image_type = "WEBP"

            if is_image:
                logger.info(f"✅ IMAGEM DETECTADA: {image_type}")
                try:
                    picture = base64.b64encode(response.content).decode('utf-8')
                    logger.info(f"✅ Imagem codificada em base64 ({len(picture)} chars)")
                    return {"chatId": chat_id, "picture": picture}
                except Exception as e:
                    logger.error(f"❌ Erro ao codificar imagem: {e}")
                    return {"chatId": chat_id, "error": f"Encoding error: {str(e)}"}
            
            # Se Content-Type indica imagem mas magic bytes não foram detectados
            elif 'image/' in content_type:
                logger.warning(f"⚠️ Content-Type é imagem ({content_type}) mas magic bytes não reconhecidos")
                try:
                    picture = base64.b64encode(response.content).decode('utf-8')
                    logger.info(f"✅ Forçando codificação como imagem ({len(picture)} chars)")
                    return {"chatId": chat_id, "picture": picture}
                except Exception as e:
                    logger.error(f"❌ Erro ao codificar: {e}")
                    return {"chatId": chat_id, "error": f"Encoding error: {str(e)}"}
            
            # Se é JSON, analisa o conteúdo
            elif 'json' in content_type:
                try:
                    json_data = response.json()
                    logger.info(f"📄 Resposta JSON recebida: {json_data}")
                    
                    # Procura por dados de imagem no JSON
                    if isinstance(json_data, dict):
                        # Se temos uma URL, fazemos download da imagem
                        if "url" in json_data and json_data["url"]:
                            image_url = json_data["url"]
                            logger.info(f"🔗 URL da imagem encontrada: {image_url}")
                            
                            try:
                                import httpx
                                async with httpx.AsyncClient(
                                    timeout=httpx.Timeout(30.0, connect=10.0),
                                    verify=False,
                                    follow_redirects=True
                                ) as img_client:
                                    logger.info(f"📥 Fazendo download da imagem...")
                                    img_response = await img_client.get(image_url)
                                    
                                    if img_response.status_code == 200:
                                        img_content_type = img_response.headers.get('content-type', '').lower()
                                        img_size = len(img_response.content)
                                        logger.info(f"✅ Imagem baixada: {img_content_type}, {img_size} bytes")
                                        
                                        # Verifica se é realmente uma imagem
                                        if img_response.content and (
                                            'image/' in img_content_type or
                                            img_response.content.startswith(b'\xff\xd8\xff') or  # JPEG
                                            img_response.content.startswith(b'\x89PNG') or       # PNG
                                            img_response.content.startswith(b'GIF')              # GIF
                                        ):
                                            picture = base64.b64encode(img_response.content).decode('utf-8')
                                            logger.info(f"✅ Imagem convertida para base64 ({len(picture)} chars)")
                                            return {"chatId": chat_id, "picture": picture}
                                        else:
                                            logger.warning(f"❌ Conteúdo baixado não é uma imagem válida")
                                            return {"chatId": chat_id, "error": "Downloaded content is not an image"}
                                    else:
                                        logger.error(f"❌ Falha no download: HTTP {img_response.status_code}")
                                        return {"chatId": chat_id, "error": f"Failed to download image: HTTP {img_response.status_code}"}
                                        
                            except Exception as download_error:
                                logger.error(f"❌ Erro no download: {download_error}")
                                return {"chatId": chat_id, "error": f"Download error: {str(download_error)}"}
                        
                        # Procura por outros campos de imagem
                        for key in ["picture", "base64", "data", "image"]:
                            if key in json_data and json_data[key]:
                                logger.info(f"🔍 Encontrado '{key}' no JSON")
                                return {"chatId": chat_id, "picture": json_data[key]}
                    
                    return {"chatId": chat_id, "error": "JSON response but no picture data found"}
                except Exception as e:
                    logger.error(f"❌ Erro ao processar JSON: {e}")
                    return {"chatId": chat_id, "error": f"JSON parsing error: {str(e)}"}
            
            # Se é texto, mostra o conteúdo
            else:
                try:
                    text_content = response.text[:1000]
                    logger.warning(f"📄 Conteúdo como texto: {text_content}")
                except Exception as e:
                    logger.error(f"❌ Erro ao ler como texto: {e}")
                
                return {"chatId": chat_id, "error": "Response is not a valid image"}
                
        except Exception as e:
            logger.error(f"❌ EXCEÇÃO GERAL: {str(e)}")
            import traceback
            logger.error(f"Stack trace: {traceback.format_exc()}")
            return {"chatId": chat_id, "error": str(e)}

    async def send_message(self, session: str, chat_id: str, message: str) -> Dict[str, Any]:
        return await self.client.request(
            "POST",
            "/api/sendText",
            {
                "chatId": chat_id,
                "text": message,
                "session": session
            }
        )