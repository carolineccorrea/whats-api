from typing import Dict, Any, Optional
import httpx
from src.config import settings
from fastapi import HTTPException
from src.logger import get_logger

logger = get_logger("waha_client")

class WAHAClient:
    def __init__(self):
        # Garante que a URL base termina com /
        self.base_url = settings.WAHA_BASE_URL.rstrip("/")
        self.api_key = settings.WAHA_API_KEY
        
        logger.info(f"[WAHA] 🚀 Cliente inicializado:")
        logger.info(f"[WAHA] Base URL: {self.base_url}")
        logger.info(f"[WAHA] API Key configurada: {'Sim' if self.api_key else 'Não'}")

    async def request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        raw_response: bool = False
    ) -> Any:
        """Generic method to make requests to WAHA API"""
        try:
            # Add session parameter if needed
            if data is None:
                data = {}
            
            # Para endpoints de API (exceto sessions), adicionar session se não estiver presente
            if (endpoint.startswith("/api/") and 
                not endpoint.startswith("/api/sessions") and 
                "session" not in data and
                "?" not in endpoint):  # Não adicionar se já tem query params na URL
                data["session"] = "default"
                logger.info("Added session=default to payload")
            
            if method.upper() == "GET" and params is None:
                params = {}
            
            # Para GET requests, adicionar session nos params apenas se necessário
            if method.upper() == "GET" and params is not None and "session" not in params:
                if (not endpoint.startswith("/api/sessions") and 
                    not endpoint == "/api/ping" and
                    not endpoint.startswith("/api/messages") and  # NÃO adicionar para /api/messages
                    "?" not in endpoint):  # Não adicionar se já tem query params na URL
                    params["session"] = "default"
                    logger.info("Added session=default to query params")
            
            logger.info(f"Endpoint: {endpoint}")
            logger.info(f"Payload: {data}")
            logger.info(f"Params: {params}")

            url = f"{self.base_url}{endpoint}"
            logger.info(f"Final URL: {url}")

            headers = {"X-Api-Key": self.api_key} if self.api_key else {}
            
            # Configuração do cliente HTTP
            client_config = {
                "headers": headers,
                "timeout": httpx.Timeout(30.0, connect=10.0),  # Aumentado timeout
                "verify": False,  # Desabilita verificação SSL para desenvolvimento
                "follow_redirects": True  # Segue redirecionamentos automaticamente
            }
            
            # Para requisições de imagem, configurações específicas
            if endpoint and ("/picture" in endpoint or "/pic" in endpoint):
                client_config.update({
                    "timeout": httpx.Timeout(60.0, connect=15.0),  # Timeout maior para imagens
                    "headers": {
                        **headers,
                        "Accept": "image/*, */*",  # Aceita qualquer tipo de imagem
                        "Cache-Control": "no-cache"  # Evita cache
                    }
                })
            
            async with httpx.AsyncClient(**client_config) as client:
                logger.info(f"Making {method} request to: {url}")
                response = None
                
                try:
                    if method.upper() == "GET":
                        logger.info(f"[WAHA] 📡 Requisição GET para: {url}")
                        logger.info(f"[WAHA] Headers: {client_config['headers']}")
                        logger.info(f"[WAHA] Params: {params}")
                        
                        response = await client.get(url, params=params)
                        
                        logger.info(f"[WAHA] ✨ Resposta recebida:")
                        logger.info(f"[WAHA] Status: {response.status_code}")
                        logger.info(f"[WAHA] Headers: {dict(response.headers)}")
                        
                        # Análise do conteúdo da resposta
                        content_type = response.headers.get('content-type', '').lower()
                        content_length = len(response.content) if response.content else 0
                        
                        logger.info(f"[WAHA] Content-Type: {content_type}")
                        logger.info(f"[WAHA] Content-Length: {content_length} bytes")
                        
                        if content_length > 0:
                            if 'image/' in content_type:
                                preview = ' '.join(f'{b:02x}' for b in response.content[:16])
                                logger.info(f"[WAHA] Primeiros bytes da imagem: {preview}")
                            elif 'json' in content_type:
                                logger.info(f"[WAHA] JSON: {response.text[:500]}")
                            else:
                                logger.info(f"[WAHA] Preview: {response.text[:200]}")
                                
                    elif method.upper() == "POST":
                        response = await client.post(url, json=data, params=params)
                    elif method.upper() == "PUT":
                        response = await client.put(url, json=data, params=params)
                    elif method.upper() == "DELETE":
                        response = await client.delete(url, params=params)
                    else:
                        return {
                            "error": True,
                            "status_code": 405,
                            "response": "Método não suportado"
                        }
                                
                except httpx.RequestError as e:
                    logger.error(f"[WAHA] ❌ Erro na requisição: {str(e)}")
                    return {
                        "error": True,
                        "status_code": 502,
                        "response": "Erro ao conectar com o serviço WhatsApp. Verifique se o serviço está ativo."
                    }
                
                if response is None:
                    logger.error("[WAHA] ❌ Nenhuma resposta recebida")
                    return {
                        "error": True,
                        "status_code": 502,
                        "response": "Não foi possível obter resposta do serviço WhatsApp."
                    }

                # Log request info
                logger.debug(f"Making {method} request to: {url}")
                logger.debug(f"Headers: {headers}")
                if data:
                    logger.debug(f"Data: {data}")
                if params:
                    logger.debug(f"Params: {params}")

                # Log response info before raising status
                logger.debug(f"Response status: {response.status_code}")
                logger.debug(f"Response headers: {dict(response.headers)}")
                
                try:
                    logger.debug(f"Response content preview: {response.text[:200]}...")
                except Exception as e:
                    logger.debug(f"Could not preview response content: {e}")

                # Não raise_for_status() aqui para permitir retry em caso de erro
                # A lógica de tratamento de erros será feita em um nível superior
                
                if raw_response:
                    return response
                
                # Se status code é erro, retorna um dict com erro
                if response.status_code >= 400:
                    logger.warning(f"[WAHA] ⚠️ Status {response.status_code}: {response.text[:200]}")
                    try:
                        error_data = response.json()
                        return {
                            "error": True,
                            "status_code": response.status_code,
                            "response": error_data
                        }
                    except:
                        return {
                            "error": True,
                            "status_code": response.status_code,
                            "response": response.text[:500]
                        }
                
                content_type = response.headers.get('content-type', '')
                logger.debug(f"Processing response with content type: {content_type}")
                
                if 'application/json' in content_type:
                    try:
                        json_response = response.json()
                        logger.debug(f"Parsed JSON response: {str(json_response)[:200]}...")
                        return json_response
                    except Exception as e:
                        logger.error(f"Failed to parse JSON response: {e}")
                        return {"error": f"Invalid JSON response: {str(e)}"}
                elif 'image' in content_type:
                    try:
                        import base64
                        image_base64 = base64.b64encode(response.content).decode('utf-8')
                        logger.debug("Successfully converted image to base64")
                        return {"data": image_base64}
                    except Exception as e:
                        logger.error(f"Failed to process image response: {e}")
                        return {"error": f"Failed to process image: {str(e)}"}
                else:
                    # Para outros tipos de conteúdo, retorna como texto
                    try:
                        text = response.text.strip()
                        logger.debug(f"Raw text response: {text[:200]}...")
                        return text
                    except Exception as e:
                        logger.error(f"Failed to get text response: {e}")
                        return {"error": f"Failed to get response text: {str(e)}"}

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error in {method} {endpoint}: {e.response.status_code} - {e.response.text[:200]}")
            # Retorna dict de erro ao invés de lançar HTTPException
            return {
                "error": True,
                "status_code": e.response.status_code,
                "response": "Erro ao comunicar com o serviço WhatsApp"
            }
        except Exception as e:
            logger.error(f"Error in proxy {method} {endpoint}: {e}")
            # Retorna dict de erro ao invés de lançar exceção
            return {
                "error": True,
                "status_code": 500,
                "response": "Erro interno ao processar a requisição"
            }