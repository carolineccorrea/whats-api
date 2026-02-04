"""
Session Initializer - Garante que a sessão está configurada corretamente
Responsabilidade: Inicializar e validar configuração da sessão WAHA no startup
"""
import httpx
from src.config import settings
from src.logger import get_logger

logger = get_logger("session_initializer")


class SessionInitializer:
    """Gerenciador de inicialização de sessões com validação"""
    
    def __init__(self):
        self.waha_base_url = settings.WAHA_BASE_URL.rstrip("/")
        self.api_key = settings.WAHA_API_KEY
    
    async def ensure_session_configured(self, session_name: str = "default") -> bool:
        """
        Garante que a sessão existe com NOWEB store configurado
        
        Args:
            session_name: Nome da sessão
            
        Returns:
            True se sucesso, False se falhou
        """
        try:
            logger.info(f"🔍 Verificando configuração da sessão: {session_name}")
            
            # 1. Verificar se sessão existe e tem store habilitado
            session_status = await self._get_session_status(session_name)
            
            if session_status:
                logger.info(f"✅ Sessão {session_name} encontrada")
                
                # Verificar se store está habilitado
                store_enabled = session_status.get("config", {}).get("noweb", {}).get("store", {}).get("enabled", False)
                
                if store_enabled:
                    logger.info(f"✅ NOWEB store já está habilitado na sessão {session_name}")
                    return True
                else:
                    logger.warning(f"⚠️ NOWEB store NÃO está habilitado. Atualizando...")
                    return await self._update_session_config(session_name)
            else:
                logger.warning(f"⚠️ Sessão {session_name} não encontrada. Criando...")
                return await self._create_session_with_store(session_name)
                
        except Exception as e:
            logger.error(f"❌ Erro ao garantir configuração da sessão: {str(e)}", exc_info=True)
            return False
    
    async def _get_session_status(self, session_name: str) -> dict:
        """Obter status da sessão"""
        try:
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.get(
                    f"{self.waha_base_url}/api/sessions/{session_name}",
                    headers={"X-Api-Key": self.api_key},
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.debug(f"Sessão {session_name} não encontrada (status {response.status_code})")
                    return None
                    
        except Exception as e:
            logger.error(f"Erro ao obter status da sessão: {str(e)}")
            return None
    
    async def _create_session_with_store(self, session_name: str) -> bool:
        """Criar nova sessão com NOWEB store habilitado"""
        try:
            payload = {
                "name": session_name,
                "config": {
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
            }
            
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.post(
                    f"{self.waha_base_url}/api/sessions",
                    json=payload,
                    headers={"X-Api-Key": self.api_key},
                    timeout=10.0
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"✅ Sessão {session_name} criada com NOWEB store habilitado")
                    return True
                else:
                    error_msg = response.text
                    logger.error(f"❌ Erro ao criar sessão: {response.status_code} - {error_msg}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao criar sessão: {str(e)}")
            return False
    
    async def _update_session_config(self, session_name: str) -> bool:
        """Atualizar configuração da sessão para habilitar NOWEB store"""
        try:
            payload = {
                "config": {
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
            }
            
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.put(
                    f"{self.waha_base_url}/api/sessions/{session_name}",
                    json=payload,
                    headers={"X-Api-Key": self.api_key},
                    timeout=10.0
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"✅ Sessão {session_name} atualizada com NOWEB store habilitado")
                    return True
                else:
                    error_msg = response.text
                    logger.error(f"❌ Erro ao atualizar sessão: {response.status_code} - {error_msg}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar sessão: {str(e)}")
            return False
    
    async def delete_and_recreate_session(self, session_name: str = "default") -> bool:
        """
        Força deleção completa e recriação da sessão
        Útil para reset completo da sessão
        """
        try:
            logger.warning(f"🔴 Deletando sessão {session_name}...")
            
            # Deletar sessão
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.delete(
                    f"{self.waha_base_url}/api/sessions/{session_name}",
                    headers={"X-Api-Key": self.api_key},
                    timeout=10.0
                )
                
                if response.status_code in [200, 204]:
                    logger.info(f"✅ Sessão {session_name} deletada")
                else:
                    logger.warning(f"⚠️ Status ao deletar: {response.status_code}")
            
            # Aguardar um pouco
            import asyncio
            await asyncio.sleep(1)
            
            # Recriar sessão
            return await self._create_session_with_store(session_name)
            
        except Exception as e:
            logger.error(f"❌ Erro ao deletar e recriar sessão: {str(e)}")
            return False


# Instância global
session_initializer = SessionInitializer()
