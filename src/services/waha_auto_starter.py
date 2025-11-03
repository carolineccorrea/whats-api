"""
WAHA Session Auto-Starter
Módulo responsável por inicializar automaticamente a sessão WAHA quando a API inicializa.
"""

import asyncio
import httpx
import logging
from typing import Optional
from src.config import settings

logger = logging.getLogger("waha_auto_starter")

class WAHASessionAutoStarter:
    """Classe responsável por gerenciar o auto-start da sessão WAHA"""
    
    def __init__(self):
        self.base_url = settings.WAHA_BASE_URL
        self.api_key = settings.WAHA_API_KEY
        self.session_name = settings.WAHA_AUTO_START_SESSION
        self.auto_start_enabled = settings.WAHA_AUTO_START
        self.timeout = 30.0
        
    def _get_headers(self) -> dict:
        """Retorna headers com API key se configurada"""
        return {"X-Api-Key": self.api_key} if self.api_key else {}
    
    async def check_waha_health(self) -> bool:
        """Verifica se o WAHA está disponível"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/api/sessions",
                    headers=self._get_headers()
                )
                is_healthy = response.status_code == 200
                logger.info(f"🏥 WAHA Health Check: {'✅ Healthy' if is_healthy else '❌ Unhealthy'} (Status: {response.status_code})")
                return is_healthy
        except Exception as e:
            logger.warning(f"⚠️ WAHA não está disponível ainda: {e}")
            return False
    
    async def get_session_status(self) -> Optional[str]:
        """Obtém o status atual da sessão"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/api/sessions/{self.session_name}",
                    headers=self._get_headers()
                )
                
                if response.status_code == 200:
                    session_data = response.json()
                    status = session_data.get('status', 'unknown')
                    logger.info(f"📱 Status da sessão '{self.session_name}': {status}")
                    return status
                elif response.status_code == 404:
                    logger.info(f"📱 Sessão '{self.session_name}' não existe ainda")
                    return None
                else:
                    logger.warning(f"⚠️ Erro ao verificar sessão: {response.status_code} - {response.text}")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Erro ao verificar status da sessão: {e}")
            return None
    
    async def start_session(self) -> bool:
        """Inicia a sessão WAHA com webhook configurado"""
        try:
            # Configurar webhook na sessão
            webhook_config = {
                "name": self.session_name,
                "webhook": {
                    "url": "http://wpp-api:8000/webhook",
                    "events": [
                        "message",
                        "message.status",
                        "session.status"
                    ]
                }
            }
            
            logger.info(f"🔗 Configurando webhook: http://wpp-api:8000/webhook")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/sessions/start",
                    json=webhook_config,
                    headers=self._get_headers()
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"🚀 Sessão '{self.session_name}' iniciada com webhook configurado!")
                    return True
                else:
                    logger.warning(f"⚠️ Falha ao iniciar sessão: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao iniciar sessão: {e}")
            return False
    
    async def wait_for_waha_availability(self, max_attempts: int = 10, delay: float = 3.0):
        """Aguarda o WAHA ficar disponível"""
        logger.info(f"⏳ Aguardando WAHA ficar disponível... (máximo {max_attempts} tentativas)")
        
        for attempt in range(1, max_attempts + 1):
            logger.info(f"🔄 Tentativa {attempt}/{max_attempts} - Verificando WAHA...")
            
            if await self.check_waha_health():
                logger.info("✅ WAHA está disponível!")
                return True
                
            if attempt < max_attempts:
                logger.info(f"⏳ Aguardando {delay}s antes da próxima tentativa...")
                await asyncio.sleep(delay)
        
        logger.error("❌ WAHA não ficou disponível dentro do tempo limite")
        return False
    
    async def auto_start_session(self) -> bool:
        """
        Processo completo de auto-start da sessão:
        1. Aguarda WAHA ficar disponível
        2. Verifica status da sessão
        3. Inicia sessão se necessário (sempre com webhook configurado)
        """
        logger.info("🤖 Iniciando processo de auto-start da sessão WAHA...")
        
        if not await self.wait_for_waha_availability():
            return False
        
        session_status = await self.get_session_status()
        if session_status is None:
            logger.info("🆕 Sessão não existe - criando nova sessão com webhook...")
            return await self.start_session()
            
        elif session_status in ['STOPPED', 'FAILED']:
            logger.info(f"🔄 Sessão está {session_status} - reiniciando com webhook...")
            # Parar a sessão antes de reiniciar
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    await client.post(
                        f"{self.base_url}/api/sessions/{self.session_name}/stop",
                        headers=self._get_headers()
                    )
                    await asyncio.sleep(2)  # Aguardar sessão parar
            except:
                pass
            return await self.start_session()
            
        elif session_status in ['STARTING', 'SCAN_QR_CODE', 'WORKING']:
            logger.info(f"✅ Sessão já está ativa ({session_status})")
            logger.warning("⚠️ Webhook pode não estar configurado - reiniciando sessão para garantir...")
            # Reiniciar para garantir webhook
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    await client.post(
                        f"{self.base_url}/api/sessions/{self.session_name}/stop",
                        headers=self._get_headers()
                    )
                    await asyncio.sleep(3)  # Aguardar sessão parar completamente
            except:
                pass
            return await self.start_session()
            
        else:
            logger.info(f"❓ Status desconhecido ({session_status}) - iniciando com webhook...")
            return await self.start_session()

# Instância global para uso na aplicação
waha_auto_starter = WAHASessionAutoStarter()

async def start_waha_session_on_startup():
    """
    Função principal para ser chamada no startup da aplicação.
    Executa o auto-start em background para não bloquear a inicialização da API.
    """
    try:
        if not waha_auto_starter.auto_start_enabled:
            logger.info("⏸️ Auto-start da sessão WAHA está desabilitado (WAHA_AUTO_START=false)")
            return
            
        logger.info(f"🤖 Auto-start habilitado para sessão '{waha_auto_starter.session_name}'")
        asyncio.create_task(waha_auto_starter.auto_start_session())
        logger.info("✅ Auto-start da sessão WAHA iniciado em background")
    except Exception as e:
        logger.error(f"❌ Erro ao iniciar auto-start da sessão WAHA: {e}")