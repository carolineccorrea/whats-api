"""
WAHA Session Initializer - Implementação
Responsabilidade: Orquestrar inicialização de sessões com NOWEB store
Depende de: SessionApiClient (sabe falar com WAHA)
Não conhece: httpx, detalhes HTTP, ou como fazer requisições
"""
from typing import Dict, Any, Optional
from src.infrastructure.adapters.session_api_client import SessionApiClient
from src.domain.interfaces.session_initializer import ISessionInitializer
from src.logger import get_logger

logger = get_logger("waha_session_initializer")


class WAHASessionInitializer(ISessionInitializer):
    """
    Orquestra inicialização de sessões WAHA com NOWEB store.
    
    Responsabilidade única: Garantir que sessão existe com NOWEB store habilitado
    Não faz: Requisições HTTP, logging detalhado, ou retry logic
    """
    
    def __init__(self, api_client: SessionApiClient):
        """
        Inicializar gerenciador de sessões.
        
        Args:
            api_client: SessionApiClient para comunicar com WAHA
        """
        self.api_client = api_client
        logger.info(f"📦 WAHASessionInitializer inicializado")
    
    async def ensure_session_exists(
        self, 
        session_name: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Garantir que sessão existe com NOWEB store habilitado.
        
        Orquestração:
        1. Tentar obter sessão existente
        2. Se não existe → criar com POST
        3. Se existe sem store → atualizar com PUT
        4. Se existe com store → retornar (idempotente)
        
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
            # Verificar se sessão existe
            existing_session = await self.api_client.get_session(session_name)
            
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
                    return await self.api_client.update_session(session_name, default_config)
                
                logger.info(f"✅ Sessão {session_name} com store habilitado")
                return existing_session
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao verificar sessão: {str(e)}")
        
        # Criar nova sessão
        logger.info(f"🆕 Criando nova sessão: {session_name}")
        return await self.api_client.create_session(session_name, default_config)
    
    async def get_session_status(self, session_name: str) -> Optional[Dict[str, Any]]:
        """Obter status de uma sessão"""
        return await self.api_client.get_session(session_name)
    
    async def delete_session(self, session_name: str) -> bool:
        """Deletar uma sessão"""
        return await self.api_client.delete_session(session_name)
