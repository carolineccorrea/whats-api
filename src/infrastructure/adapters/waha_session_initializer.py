"""
WAHA Session Initializer - Implementação
Responsabilidade: Gerenciar ciclo de vida de sessões NOWEB com store habilitado
"""
from typing import Dict, Any, Optional
import httpx
from src.domain.interfaces.session_initializer import ISessionInitializer
from src.logger import get_logger

logger = get_logger("waha_session_initializer")


class WAHASessionInitializer(ISessionInitializer):
    """Gerencia sessões WAHA com NOWEB store habilitado"""
    
    def __init__(self, base_url: str, api_key: str):
        """
        Inicializar gerenciador de sessões.
        
        Args:
            base_url: URL base da API WAHA (ex: https://waha-dev-xxx.run.app)
            api_key: API Key para autenticação
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.headers = {"X-Api-Key": api_key, "Content-Type": "application/json"}
        logger.info(f"📦 WAHASessionInitializer inicializado para {self.base_url}")
    
    async def ensure_session_exists(
        self, 
        session_name: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Garantir que sessão existe com NOWEB store habilitado.
        
        Fluxo:
        1. Tentar obter sessão existente
        2. Se não existir, criar nova
        3. Se existir, atualizar configuração se necessário
        4. Sempre garantir NOWEB store habilitado
        
        Args:
            session_name: Nome da sessão
            config: Configuração customizada (opcional)
            
        Returns:
            Status da sessão criada/atualizada
        """
        logger.info(f"🔄 Garantindo existência de sessão: {session_name}")
        
        # Configuração padrão com NOWEB store
        default_config = {
            "noweb": {
                "store": {
                    "enabled": True,
                    "full_sync": True
                }
            },
            "webhooks": [
                {
                    "url": "http://localhost:8000/webhook",
                    "events": ["message", "message.any", "message.ack", "session.status"]
                }
            ]
        }
        
        # Mergear com config customizada se fornecida
        if config:
            default_config.update(config)
        
        try:
            # 1. Tentar obter sessão existente
            existing_session = await self.get_session_status(session_name)
            
            if existing_session:
                logger.info(f"✅ Sessão {session_name} já existe")
                
                # Verificar se store está habilitado
                is_store_enabled = (
                    existing_session.get("config", {})
                    .get("noweb", {})
                    .get("store", {})
                    .get("enabled", False)
                )
                
                if not is_store_enabled:
                    logger.warning(f"⚠️ Store não habilitado em {session_name}, atualizando...")
                    return await self._update_session(session_name, default_config)
                
                logger.info(f"✅ Sessão {session_name} com store habilitado")
                return existing_session
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao verificar sessão: {str(e)}")
        
        # 2. Se não existir, criar nova
        logger.info(f"🆕 Criando nova sessão: {session_name}")
        return await self._create_session(session_name, default_config)
    
    async def get_session_status(self, session_name: str) -> Optional[Dict[str, Any]]:
        """Obter status de uma sessão"""
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0),
                verify=False
            ) as client:
                url = f"{self.base_url}/api/sessions/{session_name}"
                response = await client.get(url, headers=self.headers)
                
                if response.status_code == 200:
                    data = response.json()
                    logger.debug(f"✅ Status de {session_name}: {data.get('status')}")
                    return data
                elif response.status_code == 404:
                    logger.debug(f"❌ Sessão {session_name} não encontrada (404)")
                    return None
                else:
                    logger.warning(f"⚠️ Status {response.status_code} ao verificar {session_name}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Erro ao obter status: {str(e)}", exc_info=True)
            return None
    
    async def delete_session(self, session_name: str) -> bool:
        """
        Deletar uma sessão.
        
        Args:
            session_name: Nome da sessão
            
        Returns:
            True se deletado, False caso contrário
        """
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0),
                verify=False
            ) as client:
                url = f"{self.base_url}/api/sessions/{session_name}"
                response = await client.delete(url, headers=self.headers)
                
                if response.status_code in [200, 204]:
                    logger.info(f"🗑️ Sessão {session_name} deletada")
                    return True
                else:
                    logger.warning(f"⚠️ Status {response.status_code} ao deletar {session_name}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao deletar: {str(e)}", exc_info=True)
            return False
    
    async def _create_session(
        self, 
        session_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Criar nova sessão (privado)"""
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0),
                verify=False
            ) as client:
                url = f"{self.base_url}/api/sessions"
                payload = {"name": session_name, "config": config}
                
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    logger.info(f"✅ Sessão {session_name} criada com sucesso")
                    return data
                
                # Se já existe, tentar atualizar com PUT
                if response.status_code == 422:
                    logger.info(f"⚠️ Sessão {session_name} já existe, atualizando...")
                    return await self._update_session(session_name, config)
                
                logger.error(f"❌ Erro ao criar: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"❌ Erro ao criar sessão: {str(e)}", exc_info=True)
            return {}
    
    async def _update_session(
        self, 
        session_name: str,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Atualizar sessão existente (privado)"""
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0),
                verify=False
            ) as client:
                url = f"{self.base_url}/api/sessions/{session_name}"
                payload = {"config": config}
                
                response = await client.put(
                    url,
                    headers=self.headers,
                    json=payload
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    logger.info(f"✅ Sessão {session_name} atualizada com sucesso")
                    return data
                
                logger.error(f"❌ Erro ao atualizar: {response.status_code} - {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar sessão: {str(e)}", exc_info=True)
            return {}
