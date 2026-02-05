"""
WAHA Session Initializer - Implementação
Responsabilidade: Orquestrar inicialização de sessões com NOWEB store
Depende de: SessionApiClient (sabe falar com WAHA)
Não conhece: httpx, detalhes HTTP, ou como fazer requisições
"""
from typing import Dict, Any, Optional, List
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
    
    async def list_sessions(self) -> List[Dict[str, Any]]:
        """Listar todas as sessões"""
        logger.info(f"📋 Listando todas as sessões")
        return await self.api_client.get_sessions()
    
    async def get_session_qr(self, session_name: str) -> Dict[str, Any]:
        """
        Obter QR code de uma sessão.
        
        Args:
            session_name: Nome da sessão
            
        Returns:
            Dicionário com status e QR code em base64
        """
        logger.info(f"📲 Obtendo QR code para sessão: {session_name}")
        
        # Obter status da sessão
        session_info = await self.api_client.get_session(session_name)
        if not session_info:
            logger.error(f"❌ Sessão {session_name} não encontrada")
            return {
                "status": "error",
                "message": f"Sessão {session_name} não encontrada"
            }
        
        status = session_info.get("status", "UNKNOWN")
        logger.info(f"Session {session_name} status: {status}")
        
        # Se sessão está parada, tentar iniciar
        if status == "STOPPED":
            logger.info(f"Sessão {session_name} está STOPPED, iniciando automaticamente...")
            try:
                await self.api_client.start_session(session_name)
                # Aguardar um pouco e verificar novamente
                import asyncio
                await asyncio.sleep(5)
                session_info = await self.api_client.get_session(session_name)
                status = session_info.get("status", "UNKNOWN")
                logger.info(f"Novo status após start: {status}")
            except Exception as e:
                logger.error(f"Erro ao iniciar sessão automaticamente: {e}")
        
        # Se está esperando QR code, retornar
        if status == "SCAN_QR_CODE":
            # Tentar buscar o QR code direto do endpoint de autenticação do WAHA
            try:
                qr_response = await self.api_client.get_qr_code(session_name)
                if isinstance(qr_response, dict) and "data" in qr_response:
                    logger.info(f"✅ QR code obtido com sucesso para {session_name}")
                    return {
                        "status": "SCAN_QR_CODE",
                        "qrcode": qr_response["data"],
                        "message": "QR Code extraído com sucesso"
                    }
            except Exception as e:
                logger.warning(f"Erro ao buscar QR code do endpoint: {e}")
            
            # Fallback para o campo qrcode no objeto da sessão
            if "qrcode" in session_info:
                logger.info(f"✅ QR code obtido do objeto da sessão para {session_name}")
                return {
                    "status": "SCAN_QR_CODE",
                    "qrcode": session_info["qrcode"],
                    "message": "QR Code extraído do objeto da sessão"
                }
            
            # Se não encontrou QR code ainda
            logger.warning(f"⚠️ Sessão em SCAN_QR_CODE mas QR code não disponível ainda")
            return {
                "status": "SCAN_QR_CODE",
                "message": "Sessão está em SCAN_QR_CODE mas o QR Code ainda não está disponível. Tente novamente em alguns segundos."
            }
        
        # Se não está em SCAN_QR_CODE
        logger.info(f"Sessão {session_name} está em {status}, não precisa de QR code")
        return {
            "status": status,
            "message": f"Sessão não está em estado de scan. Status atual: {status}"
        }
    
    async def delete_session(self, session_name: str) -> bool:
        """Deletar uma sessão"""
        return await self.api_client.delete_session(session_name)
