import asyncio
import base64
import time
from typing import Any, Dict, List

from src.domain.entities.chat import Chat
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.infrastructure.adapters.waha_client import WAHAClient
from src.logger import get_logger

logger = get_logger("waha_service")

# Cache em memória com TTL para chats
_chats_cache = {}
_chats_cache_timestamps = {}
CHATS_CACHE_TTL = 60  # Cache por 60 segundos


class WAHAService(IWhatsAppService):
    def __init__(self):
        self.client = WAHAClient()

    async def _request_with_retry(
        self,
        method: str,
        endpoint: str,
        max_retries: int = 5,
        initial_delay: float = 0.5,
        timeout: float = 10.0,
    ) -> Any:
        """
        Executa uma requisição com retry agressivo e timeout.

        Args:
            method: GET, POST, PUT, DELETE
            endpoint: Endpoint WAHA
            max_retries: Número máximo de tentativas (aumentado)
            initial_delay: Delay inicial em segundos (reduzido)
            timeout: Timeout por tentativa em segundos

        Returns:
            Resposta da API
        """
        last_error = None
        last_response = None

        for attempt in range(max_retries):
            try:
                logger.info(f"🔄 Tentativa {attempt + 1}/{max_retries} para {method} {endpoint}")

                # Usar asyncio.wait_for para timeout por tentativa
                response = await asyncio.wait_for(
                    self.client.request(method, endpoint), timeout=timeout
                )

                logger.debug(f"   Resposta tipo: {type(response).__name__}")
                if isinstance(response, dict):
                    logger.debug(f"   Keys: {response.keys()}")

                # Verificar se é erro HTTP (dict com "error": True)
                if isinstance(response, dict) and response.get("error"):
                    last_response = response
                    status_code = response.get("status_code", 500)
                    logger.warning(
                        f"⚠️ Erro HTTP {status_code} na tentativa {attempt + 1}/{max_retries}"
                    )
                    logger.debug(f"   Resposta: {response}")

                    # Não retentar em certos tipos de erro, mas retornar a resposta
                    if status_code in [
                        401,
                        403,
                        404,
                        422,
                    ]:  # Erro de autenticação, permission, not found, validation
                        logger.error(
                            f"❌ Erro não-retentável: {status_code} - retornando resposta de erro"
                        )
                        return response  # Retornar a resposta de erro, não lançar exceção

                    # Para outros erros, tentar retentar
                    last_error = Exception(f"HTTP {status_code}: {response.get('response', '')}")
                else:
                    # Sucesso!
                    logger.info(f"✅ Requisição bem-sucedida na tentativa {attempt + 1}")
                    return response

            except asyncio.TimeoutError:
                last_error = Exception(f"Timeout na tentativa {attempt + 1}/{max_retries}")
                logger.warning(
                    f"⚠️ Timeout na tentativa {attempt + 1}/{max_retries} para {endpoint}"
                )

            except Exception as e:
                last_error = e
                logger.warning(f"⚠️ Erro na tentativa {attempt + 1}/{max_retries}: {str(e)[:100]}")

            # Se não foi a última tentativa, aguardar antes de retentar
            if attempt < max_retries - 1:
                delay = initial_delay * (2**attempt)  # Exponential backoff: 0.5s, 1s, 2s, 4s, 8s
                logger.info(
                    f"   ⏳ Aguardando {delay:.1f}s antes de retentar... ({attempt + 2}/{max_retries})"
                )
                await asyncio.sleep(delay)

        logger.error(f"❌ Todas as {max_retries} tentativas falharam para {endpoint}")
        if last_response and isinstance(last_response, dict) and last_response.get("error"):
            # Retornar a resposta de erro original ao invés de lançar exceção
            return last_response
        raise last_error if last_error else Exception(f"Falha em {method} {endpoint}")

    def _get_cache_key(self, session: str) -> str:
        """Gera chave de cache para uma sessão"""
        return f"chats_{session}"

    def _is_cache_valid(self, session: str) -> bool:
        """Verifica se cache está válido (não expirou)"""
        key = self._get_cache_key(session)
        if key not in _chats_cache_timestamps:
            return False
        elapsed = time.time() - _chats_cache_timestamps[key]
        is_valid = elapsed < CHATS_CACHE_TTL
        if is_valid:
            logger.debug(
                f"✅ Cache de chats para {session} ainda válido ({int(elapsed)}s de {CHATS_CACHE_TTL}s)"
            )
        else:
            logger.debug(f"⏰ Cache de chats para {session} expirou ({int(elapsed)}s)")
        return is_valid

    def _get_cached_chats(self, session: str) -> Any:
        """Obtém chats do cache se disponível"""
        key = self._get_cache_key(session)
        if key in _chats_cache and self._is_cache_valid(session):
            logger.info(f"📦 Usando cache de chats para {session}")
            return _chats_cache[key]
        return None

    def _set_cache_chats(self, session: str, chats: Any) -> None:
        """Salva chats no cache"""
        key = self._get_cache_key(session)
        _chats_cache[key] = chats
        _chats_cache_timestamps[key] = time.time()
        logger.debug(f"💾 Cache de chats para {session} atualizado")

    async def get_chats(self, session: str, sort_by: str = None, order: str = "desc") -> List[Chat]:
        try:
            logger.info(f"📱 Buscando chats para sessão: {session}")

            # 1. Verificar cache primeiro
            cached = self._get_cached_chats(session)
            if cached is not None:
                return cached

            logger.info("🌐 Cache miss, buscando da API WAHA...")

            # 2. Fazer requisição com retry agressivo
            response = await self._request_with_retry(
                "GET", f"/api/{session}/chats", max_retries=3, initial_delay=0.5, timeout=10.0
            )

            # Verificar se é erro
            if isinstance(response, dict) and response.get("error"):
                status_code = response.get("status_code", 500)
                error_data = response.get("response", {})

                # Extrair mensagem de erro - pode ser dict ou string
                if isinstance(error_data, dict):
                    error_msg = error_data.get("message", str(error_data))
                else:
                    error_msg = str(error_data)

                logger.error(f"❌ API WAHA retornou erro {status_code}: {error_msg}")
                logger.debug(f"   Response dict: {response}")
                logger.debug(f"   Status code type: {type(status_code)}, value: {status_code}")

                # Se a mensagem contém "Enable NOWEB store", é erro de store não habilitado
                if "Enable NOWEB store" in error_msg:
                    logger.error("❌ NOWEB store não está habilitado na sessão")
                    raise Exception(
                        "Enable NOWEB store: A sessão não tem armazenamento NOWEB habilitado. Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
                    )

                # Se 422 (validação), significa que o store não está habilitado
                # Tratar tanto int quanto string
                if status_code == 422 or status_code == "422":
                    logger.error("❌ Status 422: NOWEB store não está habilitado na sessão")
                    raise Exception(
                        "Enable NOWEB store: A sessão não tem armazenamento NOWEB habilitado. Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
                    )

                # Tentar usar cache expirado como fallback para outros erros
                key = self._get_cache_key(session)
                if key in _chats_cache:
                    logger.warning("⚠️ Usando cache expirado como fallback")
                    return _chats_cache[key]

                # Se não houver cache, lançar erro
                logger.error(f"❌ Erro não-recuperável com status {status_code}: {error_msg}")
                raise Exception(f"WAHA API error ({status_code}): {error_msg}")

            if not isinstance(response, list):
                logger.warning(f"Resposta inesperada ao buscar chats: {type(response)}")
                return []

            logger.info(f"✅ Encontrados {len(response)} chats para sessão {session}")

            chats_data = []
            for chat in response:
                if isinstance(chat, dict) and "id" in chat:
                    chat_obj = {
                        "id": str(chat["id"]),
                        "name": chat.get("name"),
                        "timestamp": chat.get("timestamp", 0),
                        "unreadCount": chat.get("unreadCount", 0),
                        "pinned": chat.get("pinned", False),
                        "archived": chat.get("archived", False),
                        "isGroup": chat.get("isGroup", False),
                        "lastMessage": chat.get("lastMessage", {}),
                        "raw_data": chat,
                    }
                    chats_data.append(chat_obj)

            if sort_by:
                chats_data = self._sort_chats(chats_data, sort_by, order)

            # 3. Transformar em objetos Chat e cachear
            chats = [
                Chat(
                    id=chat_data["id"],
                    name=chat_data["name"],
                )
                for chat_data in chats_data
            ]

            # Salvar no cache
            self._set_cache_chats(session, chats)

            return chats

        except Exception as e:
            logger.error(f"❌ Erro ao buscar chats: {str(e)}")
            logger.error(f"   Tipo de exceção: {type(e).__name__}")
            logger.error(f"   Full exception: {repr(e)}", exc_info=True)

            # Tentar usar cache expirado como fallback
            key = self._get_cache_key(session)
            if key in _chats_cache:
                logger.warning("⚠️ Usando cache expirado como fallback")
                return _chats_cache[key]

            raise

    def _sort_chats(self, chats_data: List[Dict], sort_by: str, order: str) -> List[Dict]:
        """
        Ordena os chats com base nos critérios especificados.

        Opções de ordenação:
        - timestamp: Por último timestamp (padrão - mais recente primeiro)
        - unread: Por mensagens não lidas (mais não lidas primeiro)
        - name: Por nome alfabético
        - pinned: Por chats fixados primeiro
        - smart: Ordenação inteligente (fixados, não lidos, timestamp)
        """
        try:
            reverse = order.lower() == "desc"

            if sort_by == "timestamp":
                return sorted(chats_data, key=lambda x: x.get("timestamp", 0), reverse=reverse)

            elif sort_by == "unread":
                return sorted(chats_data, key=lambda x: x.get("unreadCount", 0), reverse=reverse)

            elif sort_by == "name":
                return sorted(
                    chats_data, key=lambda x: (x.get("name") or "").lower(), reverse=reverse
                )

            elif sort_by == "pinned":
                return sorted(
                    chats_data,
                    key=lambda x: (x.get("pinned", False), x.get("timestamp", 0)),
                    reverse=reverse,
                )

            elif sort_by == "smart":

                def smart_sort_key(chat):
                    return (
                        not chat.get("pinned", False),
                        not chat.get("archived", False),
                        -chat.get("unreadCount", 0),
                        -chat.get("timestamp", 0),
                    )

                return sorted(chats_data, key=smart_sort_key)

            else:
                logger.warning(f"Critério de ordenação desconhecido: {sort_by}")
                return chats_data

        except Exception as e:
            logger.error(f"Erro ao ordenar chats: {e}")
            return chats_data

    async def get_messages(
        self, session: str, chat_id: str, limit: int = 100
    ) -> List[Dict[str, Any]]:
        try:
            logger.info(f"Buscando mensagens do chat {chat_id} para sessão {session}")
            response = await self.client.request(
                "GET", f"/api/{session}/chats/{chat_id}/messages", params={"limit": limit}
            )

            if not isinstance(response, list):
                logger.warning(f"Resposta inesperada ao buscar mensagens: {type(response)}")
                if isinstance(response, dict) and "error" in response:
                    logger.error(f"Erro da API WAHA: {response['error']}")
                    raise ValueError(f"API WAHA error: {response['error']}")
                return []

            logger.info(f"Encontradas {len(response)} mensagens para o chat {chat_id}")

            # Ordenar mensagens por timestamp (mais recente primeiro)
            # Garante sincronização entre histórico e dashboard
            sorted_messages = sorted(
                response,
                key=lambda msg: msg.get("timestamp", 0),
                reverse=True,  # desc: mais recente primeiro
            )

            logger.debug("✅ Mensagens ordenadas por timestamp (desc)")
            if sorted_messages:
                first_ts = sorted_messages[0].get("timestamp", 0)
                last_ts = sorted_messages[-1].get("timestamp", 0)
                logger.debug(f"   Primeira msg: {first_ts}, Última msg: {last_ts}")

            return sorted_messages
        except Exception as e:
            logger.error(f"Erro ao buscar mensagens: {str(e)}")
            raise

    async def get_chats_detailed(
        self, session: str, sort_by: str = None, order: str = "desc"
    ) -> List[Dict[str, Any]]:
        """
        Retorna chats com dados completos e ordenação.

        Args:
            session: Nome da sessão
            sort_by: Critério de ordenação (timestamp, unread, name, pinned, smart)
            order: Ordem (asc, desc)

        Returns:
            Lista de chats com dados completos
        """
        try:
            logger.info(
                f"📱 Buscando chats detalhados para sessão: {session} (ordenação: {sort_by} {order})"
            )

            # 1. Verificar cache primeiro
            cache_key = f"chats_detailed_{session}_{sort_by}_{order}"
            if cache_key in _chats_cache and self._is_cache_valid(session):
                logger.info("📦 Usando cache de chats detalhados")
                return _chats_cache[cache_key]

            logger.info("🌐 Buscando da API WAHA...")

            # 2. Fazer requisição com retry agressivo
            response = await self._request_with_retry(
                "GET", f"/api/{session}/chats", max_retries=3, initial_delay=0.5, timeout=10.0
            )

            # Verificar se é erro
            if isinstance(response, dict) and response.get("error"):
                status_code = response.get("status_code", 500)
                error_data = response.get("response", {})

                # Extrair mensagem de erro - pode ser dict ou string
                if isinstance(error_data, dict):
                    error_msg = error_data.get("message", str(error_data))
                else:
                    error_msg = str(error_data)

                logger.error(f"❌ API WAHA retornou erro {status_code}: {error_msg}")
                logger.debug(f"   Status code type: {type(status_code)}, value: {status_code}")
                logger.debug(f"   Full error data: {error_data}")

                # Se a mensagem contém "Enable NOWEB store", é erro de store não habilitado
                if "Enable NOWEB store" in error_msg:
                    logger.error("❌ NOWEB store não está habilitado na sessão")
                    raise Exception(
                        "Enable NOWEB store: A sessão não tem armazenamento NOWEB habilitado. Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
                    )

                # Se 422 (validação), significa que o store não está habilitado
                # Tratar tanto int quanto string
                if status_code == 422 or status_code == "422":
                    logger.error("❌ Status 422: NOWEB store não está habilitado na sessão")
                    raise Exception(
                        "Enable NOWEB store: A sessão não tem armazenamento NOWEB habilitado. Recrie a sessão com config.noweb.store.enabled=true"
                    )

                # Tentar usar cache expirado como fallback para outros erros
                cache_key = f"chats_detailed_{session}_{sort_by}_{order}"
                if cache_key in _chats_cache:
                    logger.warning("⚠️ Usando cache expirado como fallback")
                    return _chats_cache[cache_key]

                # Se não houver cache, lançar erro
                raise Exception(f"WAHA API error: {error_msg}")

            # Validar e processar o resultado
            if not isinstance(response, list):
                logger.warning(f"Resposta inesperada ao buscar chats: {type(response)}")
                return []

            logger.info(f"✅ Encontrados {len(response)} chats para sessão {session}")

            # Processar e enriquecer dados dos chats
            chats_data = []
            for chat in response:
                if isinstance(chat, dict) and "id" in chat:
                    chat_id = chat.get("id", {})
                    if isinstance(chat_id, dict):
                        serialized_id = chat_id.get("_serialized", str(chat_id))
                    else:
                        serialized_id = str(chat_id)

                    last_message = chat.get("lastMessage", {})
                    last_message_timestamp = last_message.get("timestamp", 0) if last_message else 0

                    chat_data = {
                        "id": serialized_id,
                        "name": chat.get("name", "Unknown"),
                        "isGroup": chat.get("isGroup", False),
                        "unreadCount": chat.get("unreadCount", 0),
                        "timestamp": chat.get("timestamp", last_message_timestamp),
                        "archived": chat.get("archived", False),
                        "pinned": chat.get("pinned", False),
                        "isMuted": chat.get("isMuted", False),
                        "lastMessage": {
                            "body": last_message.get("body", "") if last_message else "",
                            "timestamp": last_message_timestamp,
                            "fromMe": last_message.get("fromMe", False) if last_message else False,
                            "hasMedia": (
                                last_message.get("hasMedia", False) if last_message else False
                            ),
                            "type": last_message.get("type", "chat") if last_message else "chat",
                        },
                    }
                    chats_data.append(chat_data)

            if sort_by:
                chats_data = self._sort_chats_detailed(chats_data, sort_by, order)
                logger.info(f"Chats ordenados por: {sort_by} ({order})")

            # Salvar no cache
            cache_key = f"chats_detailed_{session}_{sort_by}_{order}"
            self._set_cache_chats(session, chats_data)

            return chats_data

        except Exception as e:
            logger.error(f"❌ Erro em get_chats_detailed: {str(e)}", exc_info=True)
            raise

    def _sort_chats_detailed(self, chats_data: List[Dict], sort_by: str, order: str) -> List[Dict]:
        """Versão detalhada da ordenação de chats"""
        try:
            reverse = order.lower() == "desc"

            if sort_by == "timestamp":
                return sorted(chats_data, key=lambda x: x.get("timestamp", 0), reverse=reverse)

            elif sort_by == "unread":
                return sorted(chats_data, key=lambda x: x.get("unreadCount", 0), reverse=reverse)

            elif sort_by == "name":
                return sorted(
                    chats_data, key=lambda x: (x.get("name") or "").lower(), reverse=reverse
                )

            elif sort_by == "pinned":
                return sorted(
                    chats_data,
                    key=lambda x: (x.get("pinned", False), x.get("timestamp", 0)),
                    reverse=reverse,
                )

            elif sort_by == "smart":

                def smart_sort_key(chat):
                    return (
                        not chat.get("pinned", False),  # Fixados primeiro
                        chat.get("archived", False),  # Não arquivados primeiro
                        -chat.get("unreadCount", 0),  # Mais não lidas primeiro
                        -chat.get("timestamp", 0),  # Mais recentes primeiro
                    )

                return sorted(chats_data, key=smart_sort_key)

            else:
                logger.warning(f"Critério de ordenação desconhecido: {sort_by}")
                return chats_data

        except Exception as e:
            logger.error(f"Erro ao ordenar chats detalhados: {e}")
            return chats_data

    async def get_chat_picture(self, session: str, chat_id: str) -> Dict[str, Any]:
        try:
            logger.info("=" * 50)
            logger.info(f"📱 BUSCANDO FOTO DO CHAT: {chat_id}")
            logger.info("=" * 50)

            # Fazendo a requisição
            logger.info("➡️ Fazendo requisição para API WAHA...")
            response = await self.client.request(
                "GET", f"/api/{session}/chats/{chat_id}/picture", raw_response=True
            )

            # Log detalhado da resposta
            logger.info("📥 RESPOSTA RECEBIDA:")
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
            content_type = response.headers.get("content-type", "").lower()
            content_length = len(response.content) if response.content else 0

            logger.info("📊 ANÁLISE DO CONTEÚDO:")
            logger.info(f"   Content-Type: {content_type}")
            logger.info(f"   Content-Length: {content_length} bytes")

            if content_length == 0:
                logger.warning("❌ Resposta vazia")
                return {"chatId": chat_id, "error": "Empty response"}

            # Log dos primeiros bytes para debug
            preview = " ".join(f"{b:02x}" for b in response.content[:32])
            logger.info(f"   Primeiros bytes: {preview}")

            # Detecta formato de imagem pelos magic bytes
            is_image = False
            image_type = None

            if response.content.startswith(b"\xff\xd8\xff"):
                is_image = True
                image_type = "JPEG"
            elif response.content.startswith(b"\x89PNG"):
                is_image = True
                image_type = "PNG"
            elif response.content.startswith(b"GIF"):
                is_image = True
                image_type = "GIF"
            elif response.content.startswith(b"RIFF") and b"WEBP" in response.content[:12]:
                is_image = True
                image_type = "WEBP"

            if is_image:
                logger.info(f"✅ IMAGEM DETECTADA: {image_type}")
                try:
                    picture = base64.b64encode(response.content).decode("utf-8")
                    logger.info(f"✅ Imagem codificada em base64 ({len(picture)} chars)")
                    return {"chatId": chat_id, "picture": picture}
                except Exception as e:
                    logger.error(f"❌ Erro ao codificar imagem: {e}")
                    return {"chatId": chat_id, "error": f"Encoding error: {str(e)}"}

            # Se Content-Type indica imagem mas magic bytes não foram detectados
            elif "image/" in content_type:
                logger.warning(
                    f"⚠️ Content-Type é imagem ({content_type}) mas magic bytes não reconhecidos"
                )
                try:
                    picture = base64.b64encode(response.content).decode("utf-8")
                    logger.info(f"✅ Forçando codificação como imagem ({len(picture)} chars)")
                    return {"chatId": chat_id, "picture": picture}
                except Exception as e:
                    logger.error(f"❌ Erro ao codificar: {e}")
                    return {"chatId": chat_id, "error": f"Encoding error: {str(e)}"}

            # Se é JSON, analisa o conteúdo
            elif "json" in content_type:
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
                                    verify=True,
                                    follow_redirects=True,
                                ) as img_client:
                                    logger.info("📥 Fazendo download da imagem...")
                                    img_response = await img_client.get(image_url)

                                    if img_response.status_code == 200:
                                        img_content_type = img_response.headers.get(
                                            "content-type", ""
                                        ).lower()
                                        img_size = len(img_response.content)
                                        logger.info(
                                            f"✅ Imagem baixada: {img_content_type}, {img_size} bytes"
                                        )

                                        # Verifica se é realmente uma imagem
                                        if img_response.content and (
                                            "image/" in img_content_type
                                            or img_response.content.startswith(
                                                b"\xff\xd8\xff"
                                            )  # JPEG
                                            or img_response.content.startswith(b"\x89PNG")  # PNG
                                            or img_response.content.startswith(b"GIF")  # GIF
                                        ):
                                            picture = base64.b64encode(img_response.content).decode(
                                                "utf-8"
                                            )
                                            logger.info(
                                                f"✅ Imagem convertida para base64 ({len(picture)} chars)"
                                            )
                                            return {"chatId": chat_id, "picture": picture}
                                        else:
                                            logger.warning(
                                                "❌ Conteúdo baixado não é uma imagem válida"
                                            )
                                            return {
                                                "chatId": chat_id,
                                                "error": "Downloaded content is not an image",
                                            }
                                    else:
                                        logger.error(
                                            f"❌ Falha no download: HTTP {img_response.status_code}"
                                        )
                                        return {
                                            "chatId": chat_id,
                                            "error": f"Failed to download image: HTTP {img_response.status_code}",
                                        }

                            except Exception as download_error:
                                logger.error(f"❌ Erro no download: {download_error}")
                                return {
                                    "chatId": chat_id,
                                    "error": f"Download error: {str(download_error)}",
                                }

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

    async def get_contact(self, session: str, contact_id: str) -> Dict[str, Any]:
        """
        Busca informações de um contato (nome real, etc).

        Endpoint WAHA: GET /api/contacts?session=default&contactId=5524998808299@c.us

        Args:
            session: Nome da sessão
            contact_id: ID do contato (formato: 5524998808299@c.us ou similar)

        Returns:
            Dict com dados do contato: {id, name, pushname, ...}
        """
        try:
            logger.debug(f"🔍 Buscando contato: {contact_id}")

            # Usar endpoint /api/contacts com query params
            response = await self.client.request(
                "GET", "/api/contacts", params={"session": session, "contactId": contact_id}
            )

            logger.debug(f"✅ Contato {contact_id} retornou: {type(response).__name__}")

            # Se é dict e não tem erro
            if isinstance(response, dict) and not response.get("error"):
                return response
            else:
                logger.debug(
                    f"⚠️  Erro ao buscar contato {contact_id}: {response.get('error', 'Unknown error')}"
                )
                return {}

        except Exception as e:
            logger.debug(f"⚠️  Exceção ao buscar contato {contact_id}: {e}")
            return {}

    async def send_message(self, session: str, chat_id: str, message: str) -> Dict[str, Any]:
        return await self.client.request(
            "POST", "/api/sendText", {"chatId": chat_id, "text": message, "session": session}
        )

    async def get_chats_with_messages(
        self,
        session: str,
        page: int = 0,
        page_size: int = 20,
        sort_by: str = "smart",
        order: str = "desc",
        message_count: int = 5,
    ) -> Dict[str, Any]:
        """
        Busca chats com últimas mensagens de forma paginada (dados brutos).

        RESPONSABILIDADE DESTE MÉTODO:
        - Fazer requisições HTTP às APIs WAHA
        - Paginar chats
        - Buscar mensagens em paralelo
        - Retornar dados estruturados (SEM enriquecimento de negócio)

        ENRIQUECIMENTO DE NEGÓCIO:
        - Veja GetChatsWithMessagesUseCase para lógica de extração de lastReceivedMessage

        Args:
            session: Nome da sessão
            page: Página (0-based)
            page_size: Quantos chats por página (padrão 20)
            sort_by: Critério de ordenação (smart, timestamp, unread, name, pinned)
            order: Ordem (asc, desc)
            message_count: Quantas últimas mensagens por chat (padrão 5)

        Returns:
            Dict com chats brutos, mensagens e info de paginação
        """
        try:
            logger.info(
                f"📱 Buscando chats com mensagens - page={page}, page_size={page_size}, message_count={message_count}"
            )

            # 1. Buscar todos os chats (com cache)
            chats = await self.get_chats_detailed(session, sort_by, order)
            total_chats = len(chats)

            # 2. Calcular paginação
            start_idx = page * page_size
            end_idx = start_idx + page_size
            chats_paginated = chats[start_idx:end_idx]
            has_next = end_idx < total_chats

            logger.info(f"📄 Página {page}: chats {start_idx}-{end_idx-1} de {total_chats}")

            # 3. Buscar mensagens em paralelo para todos os chats da página
            async def fetch_messages_for_chat(chat_data):
                try:
                    messages = await self._request_with_retry(
                        "GET",
                        f"/api/{session}/chats/{chat_data['id']}/messages",
                        max_retries=2,
                        initial_delay=0.3,
                        timeout=5.0,
                    )

                    # Verificar se é erro
                    if isinstance(messages, dict) and messages.get("error"):
                        logger.warning(
                            f"⚠️ Erro ao buscar mensagens do chat {chat_data['id']}: {messages.get('response')}"
                        )
                        return []

                    if not isinstance(messages, list):
                        logger.warning(
                            f"Resposta inesperada para mensagens do chat {chat_data['id']}"
                        )
                        return []

                    # Ordenar por timestamp (desc - mais recente primeiro)
                    # Garante sincronização entre histórico e dashboard
                    sorted_messages = sorted(
                        messages,
                        key=lambda msg: msg.get("timestamp", 0),
                        reverse=True,  # desc: mais recente primeiro
                    )

                    # Pegar apenas as últimas N mensagens (já ordenadas)
                    last_messages = (
                        sorted_messages[:message_count] if len(sorted_messages) > 0 else []
                    )
                    logger.debug(
                        f"✅ Recuperadas {len(last_messages)} mensagens do chat {chat_data['id']}"
                    )
                    return last_messages

                except Exception as e:
                    logger.warning(
                        f"❌ Erro ao buscar mensagens do chat {chat_data['id']}: {str(e)}"
                    )
                    return []

            # Executar requisições de mensagens em paralelo
            logger.info(f"🔄 Buscando mensagens em paralelo para {len(chats_paginated)} chats...")
            messages_tasks = [fetch_messages_for_chat(chat) for chat in chats_paginated]
            all_messages = await asyncio.gather(*messages_tasks, return_exceptions=True)

            # 4. Montar resposta com chats + mensagens (dados brutos)
            result_data = []
            for chat, messages in zip(chats_paginated, all_messages):
                # Tratar exceções do gather
                if isinstance(messages, Exception):
                    logger.warning(f"Exception no gather para chat {chat.get('id')}: {messages}")
                    messages = []

                result_data.append({"chat": chat, "lastMessages": messages})

            logger.info(f"✅ Retornando {len(result_data)} chats com mensagens")

            return {
                "status": "success",
                "data": result_data,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_chats": total_chats,
                    "total_pages": (total_chats + page_size - 1) // page_size,
                    "has_next": has_next,
                    "has_previous": page > 0,
                    "message_count_per_chat": message_count,
                },
                "sort_by": sort_by,
                "order": order,
            }

        except Exception as e:
            error_str = str(e)
            logger.error(f"❌ Erro ao buscar chats com mensagens: {error_str}", exc_info=True)

            # Parse do erro para mensagem mais clara
            error_message = error_str
            error_type = "unknown"
            suggestion = None

            # Verificar se é erro de NOWEB store não habilitado
            if "Enable NOWEB store" in error_str:
                error_type = "store_not_enabled"
                error_message = "NOWEB store não está habilitado na sessão"
                suggestion = "Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
            elif "config.noweb.store" in error_str:
                error_type = "store_not_enabled"
                error_message = "NOWEB store não está habilitado na sessão"
                suggestion = "Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
            elif "'message': 'Enable NOWEB store" in error_str:
                # Dict formatado como string que contém a mensagem
                error_type = "store_not_enabled"
                error_message = "NOWEB store não está habilitado na sessão"
                suggestion = "Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
            elif "status_code" in error_str and ("422" in error_str or "400" in error_str):
                error_type = "store_not_enabled"
                error_message = "NOWEB store não está habilitado na sessão"
                suggestion = "Recrie a sessão com config.noweb.store.enabled=true e config.noweb.store.full_sync=true"
            elif "Bad Request" in error_str or "400" in error_str:
                # Poderia ser erro de store, mas se não contiver Enable NOWEB, é outro erro
                error_type = "bad_request"
                error_message = "Requisição inválida para WAHA"
            elif "Timeout" in error_str:
                error_type = "timeout"
                error_message = "Timeout ao comunicar com WAHA"
            elif "Connection" in error_str:
                error_type = "connection_error"
                error_message = "Erro de conexão com WAHA"

            response = {
                "status": "error",
                "error": error_message,
                "error_type": error_type,
                "data": [],
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_chats": 0,
                    "total_pages": 0,
                    "has_next": False,
                    "has_previous": False,
                },
            }

            # Adicionar sugestão se houver
            if suggestion:
                response["suggestion"] = suggestion

            return response
