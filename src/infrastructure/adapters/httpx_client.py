"""
Adapter: Httpx Client
Responsabilidade: Implementar IHttpClient usando httpx
Única classe que conhece sobre httpx
"""
from typing import Dict, Any, Optional
import httpx
from src.domain.interfaces.http_client import IHttpClient
from src.logger import get_logger

logger = get_logger("httpx_client")


class HttpxClient(IHttpClient):
    """Implementação de IHttpClient usando httpx"""
    
    def __init__(self, verify: bool = False, timeout: float = 10.0):
        """
        Inicializar cliente HTTP.
        
        Args:
            verify: Se deve verificar SSL (False para dev)
            timeout: Timeout padrão para requisições
        """
        self.verify = verify
        self.timeout = timeout
        logger.info(f"📡 HttpxClient inicializado (verify={verify}, timeout={timeout})")
    
    async def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = None
    ) -> Dict[str, Any]:
        """Fazer requisição GET"""
        timeout = timeout or self.timeout
        
        # Log headers (sem expor API key completa)
        if headers:
            safe_headers = {k: (v[:4] + '***' if k.lower() == 'x-api-key' and v else v) for k, v in headers.items()}
            logger.debug(f"📤 GET {url}")
            logger.debug(f"   Headers: {safe_headers}")
        
        try:
            async with httpx.AsyncClient(verify=self.verify, timeout=timeout) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                # Log resposta
                logger.debug(f"📥 GET {url} -> Status {response.status_code}")
                
                try:
                    result = response.json()
                    logger.debug(f"   Response JSON: {str(result)[:200]}")
                    return result
                except Exception as json_err:
                    logger.warning(f"⚠️ Erro ao parsear JSON: {json_err}")
                    logger.warning(f"   Response text: {response.text[:200]}")
                    raise
        except httpx.HTTPStatusError as e:
            logger.warning(f"❌ HTTP {e.response.status_code}: {url}")
            if e.response.status_code == 404:
                return None
            raise
        except Exception as e:
            logger.error(f"❌ Erro em GET {url}: {str(e)}", exc_info=True)
            raise
    
    async def post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        timeout: float = None
    ) -> Dict[str, Any]:
        """Fazer requisição POST"""
        timeout = timeout or self.timeout
        
        try:
            async with httpx.AsyncClient(verify=self.verify, timeout=timeout) as client:
                response = await client.post(url, headers=headers, json=json)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as e:
            logger.warning(f"❌ HTTP {e.response.status_code}: {url}")
            if e.response.status_code == 422:
                # Já existe
                try:
                    return e.response.json()
                except:
                    return {"status": 422, "error": "Conflict"}
            raise
        except Exception as e:
            logger.error(f"❌ Erro em POST {url}: {str(e)}", exc_info=True)
            raise
    
    async def put(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        timeout: float = None
    ) -> Dict[str, Any]:
        """Fazer requisição PUT"""
        timeout = timeout or self.timeout
        
        try:
            async with httpx.AsyncClient(verify=self.verify, timeout=timeout) as client:
                response = await client.put(url, headers=headers, json=json)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"❌ Erro em PUT {url}: {str(e)}", exc_info=True)
            raise
    
    async def delete(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = None
    ) -> bool:
        """Fazer requisição DELETE"""
        timeout = timeout or self.timeout
        
        try:
            async with httpx.AsyncClient(verify=self.verify, timeout=timeout) as client:
                response = await client.delete(url, headers=headers)
                response.raise_for_status()
                return response.status_code in [200, 204]
        except Exception as e:
            logger.error(f"❌ Erro em DELETE {url}: {str(e)}", exc_info=True)
            return False
