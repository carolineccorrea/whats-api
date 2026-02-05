"""
Session API Client
Responsabilidade: Conhecer a API WAHA (endpoints, formatos)
Não conhece sobre retry, logging ou orquestração
"""
from typing import Dict, Any, Optional, List
from src.domain.interfaces.http_client import IHttpClient
from src.logger import get_logger

logger = get_logger("session_api_client")


class SessionApiClient:
    """Client para comunicar com WAHA API de sessões"""
    
    def __init__(self, base_url: str, api_key: str, http_client: IHttpClient):
        """
        Inicializar client WAHA.
        
        Args:
            base_url: URL base (ex: https://waha-dev-xxx.run.app)
            api_key: API Key para autenticação
            http_client: Implementação de IHttpClient
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.http_client = http_client
        self.headers = {
            "X-Api-Key": api_key,
            "Content-Type": "application/json"
        }
        logger.info(f"🔗 SessionApiClient: {self.base_url}")
        logger.info(f"🔑 SessionApiClient API Key: {'***' + api_key[-4:] if api_key else 'VAZIA'}")
    
    async def get_session(self, session_name: str) -> Optional[Dict[str, Any]]:
        """
        Obter dados de sessão existente.
        
        Returns:
            Dict com dados da sessão ou None se não existe
        """
        try:
            url = f"{self.base_url}/api/sessions/{session_name}"
            result = await self.http_client.get(url, headers=self.headers)
            return result
        except Exception as e:
            logger.debug(f"Sessão {session_name} não encontrada: {e}")
            return None
    
    async def get_sessions(self) -> List[Dict[str, Any]]:
        """Obter lista de todas as sessões"""
        try:
            url = f"{self.base_url}/api/sessions"
            result = await self.http_client.get(url, headers=self.headers)
            if isinstance(result, list):
                return result
            return []
        except Exception as e:
            logger.error(f"Erro ao listar sessões: {e}")
            return []
    
    async def create_session(
        self,
        session_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Criar nova sessão"""
        url = f"{self.base_url}/api/sessions"
        payload = {"name": session_name, "config": config}
        
        logger.debug(f"📝 Criando sessão: {session_name}")
        result = await self.http_client.post(
            url,
            headers=self.headers,
            json=payload
        )
        logger.debug(f"✅ Sessão criada: {result.get('name')}")
        return result
    
    async def update_session(
        self,
        session_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Atualizar sessão existente"""
        url = f"{self.base_url}/api/sessions/{session_name}"
        payload = {"config": config}
        
        logger.debug(f"📝 Atualizando sessão: {session_name}")
        result = await self.http_client.put(
            url,
            headers=self.headers,
            json=payload
        )
        logger.debug(f"✅ Sessão atualizada: {result.get('name')}")
        return result
    
    async def delete_session(self, session_name: str) -> bool:
        """Deletar sessão"""
        url = f"{self.base_url}/api/sessions/{session_name}"
        
        logger.debug(f"🗑️  Deletando sessão: {session_name}")
        success = await self.http_client.delete(url, headers=self.headers)
        if success:
            logger.debug(f"✅ Sessão deletada: {session_name}")
        return success
    
    async def start_session(self, session_name: str) -> Dict[str, Any]:
        """Iniciar sessão"""
        url = f"{self.base_url}/api/sessions/{session_name}/start"
        
        logger.debug(f"▶️  Iniciando sessão: {session_name}")
        result = await self.http_client.post(
            url,
            headers=self.headers,
            json={}
        )
        logger.debug(f"✅ Sessão iniciada: {session_name}")
        return result
    
    async def get_qr_code(self, session_name: str) -> Dict[str, Any]:
        """
        Obter QR code de autenticação em base64.
        
        Segue a documentação do WAHA:
        - GET /api/{session}/auth/qr com Accept: application/json retorna base64
        - Resposta: { "mimetype": "image/png", "data": "base64-encoded-data" }
        
        Returns:
            Dict com mimetype e data (base64)
        """
        url = f"{self.base_url}/api/{session_name}/auth/qr"
        
        # Headers específicos para obter QR em base64 conforme docs do WAHA
        qr_headers = {
            "X-Api-Key": self.api_key,
            "Accept": "application/json"
        }
        
        logger.debug(f"📲 Obtendo QR code (base64) para: {session_name}")
        logger.debug(f"   URL: {url}")
        logger.debug(f"   Headers: X-Api-Key: ***{self.api_key[-4:]}, Accept: application/json")
        
        try:
            result = await self.http_client.get(url, headers=qr_headers)
            logger.debug(f"✅ QR code obtido para: {session_name}")
            logger.debug(f"   Response type: {type(result)}")
            logger.debug(f"   Response keys: {result.keys() if isinstance(result, dict) else 'N/A'}")
            return result
        except Exception as e:
            logger.error(f"❌ Erro ao obter QR code: {e}")
            raise
