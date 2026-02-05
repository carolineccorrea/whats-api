"""
WAHA Session Auto-Starter
Módulo responsável por inicializar automaticamente a sessão WAHA quando a API inicializa.
"""

import asyncio
import httpx
import logging
import os
from typing import Optional
from src.config import settings

logger = logging.getLogger("waha_auto_starter")

# Webhook URL - prioriza variável de ambiente, depois fallback
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "http://localhost:8000/webhook")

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
        """Inicia a sessão WAHA com NOWEB store habilitado e restart automático"""
        try:
            logger.info(f"🚀 Iniciando sessão '{self.session_name}' com NOWEB store...")
            
            # Payload com NOWEB store habilitado desde o início
            # CRÍTICO: O store só funciona se configurado NA CRIAÇÃO da sessão
            # CRÍTICO: start=true garante que a sessão inicie automaticamente
            payload = {
                "name": self.session_name,
                "start": True,  # Iniciar automaticamente
                "config": {
                    "noweb": {
                        "store": {
                            "enabled": True,
                            "fullSync": True
                        }
                    },
                    # CRÍTICO: Isso faz a sessão reiniciar automaticamente após restart do container
                    "metadata": {
                        "autoRestart": True
                    }
                }
            }
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Usar /api/sessions/start para criar E iniciar com config
                response = await client.post(
                    f"{self.base_url}/api/sessions/start",
                    json=payload,
                    headers=self._get_headers()
                )
                
                if response.status_code in [200, 201]:
                    logger.info(f"✅ Sessão '{self.session_name}' iniciada com NOWEB store!")
                    # Aguardar 3 segundos para a sessão estabilizar
                    await asyncio.sleep(3)
                    # Configurar webhook APÓS a sessão estar ativa
                    await self.configure_webhook()
                    return True
                else:
                    logger.warning(f"⚠️ Falha ao iniciar sessão: {response.status_code} - {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao iniciar sessão: {e}")
            return False
    
    async def configure_webhook(self) -> bool:
        """Configura webhook usando PUT com config.webhooks (única forma que WAHA aceita)"""
        try:
            logger.info(f"🔗 Configurando webhook via PUT: {WEBHOOK_URL}")
            logger.debug(f"   Base URL: {self.base_url}")
            logger.debug(f"   Session: {self.session_name}")
            
            # Payload correto para WAHA - usar config.webhooks (array)
            # IMPORTANTE: Incluir NOWEB store para habilitar endpoints de chats
            payload = {
                "name": self.session_name,
                "config": {
                    "noweb": {
                        "store": {
                            "enabled": True,
                            "fullSync": True
                        }
                    },
                    "webhooks": [{
                        "url": WEBHOOK_URL,
                        "events": [
                            "message",           # Mensagens recebidas
                            "message.any",       # Qualquer mensagem (incluindo suas)
                            "message.ack",       # Status de entrega/leitura
                            "session.status"     # Mudanças de status da sessão
                        ]
                    }]
                }
            }
            
            logger.debug(f"   Payload: {payload}")
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.put(
                    f"{self.base_url}/api/sessions/{self.session_name}",
                    json=payload,
                    headers=self._get_headers()
                )
                
                logger.debug(f"   Response status: {response.status_code}")
                
                if response.status_code in [200, 201]:
                    logger.info(f"✅ Webhook configurado com sucesso!")
                    logger.info(f"   URL: {WEBHOOK_URL}")
                    logger.info(f"   Eventos: message, message.any, message.ack, session.status")
                    return True
                else:
                    logger.warning(f"⚠️ Falha ao configurar webhook: {response.status_code}")
                    try:
                        resp_json = response.json()
                        logger.debug(f"   Resposta: {resp_json}")
                    except:
                        logger.debug(f"   Resposta: {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao configurar webhook: {e}", exc_info=True)
            return False
    
    async def ensure_webhook_configured(self) -> bool:
        """Garante que o webhook está configurado (verifica e reaplica se necessário)"""
        try:
            logger.info(f"🔍 Verificando webhook da sessão '{self.session_name}'...")
            # Obter status da sessão para verificar webhook
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/api/sessions/{self.session_name}",
                    headers=self._get_headers()
                )
                
                if response.status_code == 200:
                    session_data = response.json()
                    # Safe nested access - handle None values
                    config = session_data.get("config") or {}
                    webhooks = config.get("webhooks") or []
                    
                    if webhooks and len(webhooks) > 0:
                        logger.info(f"✅ Webhook já está configurado: {webhooks[0].get('url')}")
                        return True
                    else:
                        logger.warning(f"⚠️ Webhook não está configurado - reconfigurando agora...")
                        result = await self.configure_webhook()
                        if result:
                            logger.info(f"✅ Webhook reconfigurado com sucesso!")
                        else:
                            logger.error(f"❌ Falha ao reconfigurar webhook")
                        return result
                else:
                    logger.warning(f"⚠️ Não consegui verificar webhook: {response.status_code}")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Erro ao verificar webhook: {e}", exc_info=True)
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
        
        IMPORTANTE: Nunca reinicia sessão que já está autenticada!
        """
        logger.info("🤖 Iniciando processo de auto-start da sessão WAHA...")
        
        if not await self.wait_for_waha_availability():
            return False
        
        session_status = await self.get_session_status()
        
        if session_status is None:
            logger.info("🆕 Sessão não existe - criando nova sessão com webhook...")
            return await self.start_session()
        
        # CRÍTICO: Se está WORKING, apenas garantir webhook e NÃO tocar na sessão
        if session_status == 'WORKING':
            logger.info("🎉 Sessão WAHA está WORKING - mantendo conexão ativa!")
            logger.info("📌 Garantindo que webhook está configurado...")
            await self.ensure_webhook_configured()
            return True
        
        # Se está esperando QR Code, também não reiniciar
        if session_status == 'SCAN_QR_CODE':
            logger.warning("⚠️ Aguardando scan do QR code... NÃO reiniciando para não perder o código!")
            return True
        
        # Se está iniciando, aguardar
        if session_status == 'STARTING':
            logger.info("⏳ Sessão está iniciando... aguardando...")
            return True
            
        # Somente reinicia se STOPPED ou FAILED
        if session_status in ['STOPPED', 'FAILED']:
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
        
        # Status desconhecido - logar mas não reiniciar
        logger.warning(f"❓ Status desconhecido ({session_status}) - verificando webhook apenas...")
        await self.ensure_webhook_configured()
        return True
    
    async def monitor_and_recover_session(self):
        """
        Monitora continuamente o status da sessão e tenta recuperar se falhar.
        Executa em loop infinito durante toda a vida da aplicação.
        
        Estratégia:
        - Check a cada 60 segundos se a sessão está OK
        - Se FAILED, tenta reiniciar imediatamente
        - Implementa exponential backoff para falhas repetidas
        - NÃO reconfigura webhook constantemente (só na criação)
        """
        logger.info(f"🔍 Monitor de sessão iniciado para '{self.session_name}'")
        
        consecutive_failures = 0
        max_consecutive_failures = 3
        base_retry_delay = 5.0
        last_webhook_check = 0
        webhook_check_interval = 300  # Verificar webhook a cada 5 minutos, não a cada 30s
        
        while True:
            try:
                await asyncio.sleep(60)  # Check a cada 60 segundos (menos agressivo)
                
                session_status = await self.get_session_status()
                
                if session_status is None:
                    # Sessão ainda não existe - não fazer nada
                    consecutive_failures = 0
                    continue
                
                elif session_status == "FAILED":
                    consecutive_failures += 1
                    logger.warning(f"⚠️ Sessão FALHOU! (tentativa de recuperação {consecutive_failures}/{max_consecutive_failures})")
                    
                    # Calcular delay com exponential backoff
                    retry_delay = base_retry_delay * (2 ** (consecutive_failures - 1))
                    logger.info(f"⏳ Aguardando {retry_delay}s antes de tentar reiniciar...")
                    
                    await asyncio.sleep(retry_delay)
                    
                    # Tentar reiniciar
                    logger.info(f"🔄 Tentando reiniciar sessão '{self.session_name}'...")
                    try:
                        async with httpx.AsyncClient(timeout=self.timeout) as client:
                            # Parar a sessão
                            await client.post(
                                f"{self.base_url}/api/sessions/{self.session_name}/stop",
                                headers=self._get_headers()
                            )
                            await asyncio.sleep(2)
                        
                        # Iniciar a sessão
                        success = await self.start_session()
                        if success:
                            logger.info(f"✅ Sessão reiniciada com sucesso!")
                            consecutive_failures = 0
                        else:
                            logger.error(f"❌ Falha ao reiniciar sessão")
                            
                    except Exception as e:
                        logger.error(f"❌ Erro ao tentar reiniciar sessão: {e}")
                    
                    # Se muitas falhas consecutivas, dar aviso
                    if consecutive_failures >= max_consecutive_failures:
                        logger.critical(f"🚨 Sessão falhou {consecutive_failures} vezes consecutivas! Pode precisar de intervenção manual.")
                        # Resetar contador para tentar novamente em 5 minutos
                        consecutive_failures = 0
                        await asyncio.sleep(300)  # Esperar 5 minutos antes de tentar novamente
                
                elif session_status in ["WORKING", "SCAN_QR_CODE", "STARTING"]:
                    # Sessão está saudável
                    consecutive_failures = 0
                    
                    # Se estiver WORKING, verificar webhook apenas periodicamente (não a cada check)
                    if session_status == "WORKING":
                        import time
                        current_time = time.time()
                        if current_time - last_webhook_check > webhook_check_interval:
                            logger.debug(f"✅ Sessão '{self.session_name}' está OK (WORKING) - verificando webhook")
                            try:
                                await self.ensure_webhook_configured()
                                last_webhook_check = current_time
                            except Exception as e:
                                logger.warning(f"⚠️ Erro ao garantir webhook: {e}")
                    elif session_status == "SCAN_QR_CODE":
                        logger.info(f"📱 Sessão '{self.session_name}' aguardando QR code")
                    else:
                        logger.debug(f"✅ Sessão '{self.session_name}' está OK ({session_status})")
                
                else:
                    # Status desconhecido - reseta contador
                    consecutive_failures = 0
                    logger.debug(f"📱 Status da sessão: {session_status}")
                    
            except Exception as e:
                logger.error(f"❌ Erro no monitor de sessão: {e}")
                await asyncio.sleep(10)  # Aguardar antes de tentar novamente

# Instância global para uso na aplicação
waha_auto_starter = WAHASessionAutoStarter()

async def start_waha_session_on_startup():
    """
    Função principal para ser chamada no startup da aplicação.
    Executa o auto-start e o monitor em background para não bloquear a inicialização da API.
    """
    try:
        if not waha_auto_starter.auto_start_enabled:
            logger.info("⏸️ Auto-start da sessão WAHA está desabilitado (WAHA_AUTO_START=false)")
            return
            
        logger.info(f"🤖 Auto-start habilitado para sessão '{waha_auto_starter.session_name}'")
        
        # Inicia o auto-start da sessão
        asyncio.create_task(waha_auto_starter.auto_start_session())
        logger.info("✅ Auto-start da sessão WAHA iniciado em background")
        
        # Inicia o monitor de recuperação da sessão
        asyncio.create_task(waha_auto_starter.monitor_and_recover_session())
        logger.info("✅ Monitor de recuperação da sessão WAHA iniciado em background")
        
    except Exception as e:
        logger.error(f"❌ Erro ao iniciar auto-start da sessão WAHA: {e}")