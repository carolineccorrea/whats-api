"""
WAHA Session Initializer - Implementação
Responsabilidade: Orquestrar inicialização de sessões com NOWEB store
Depende de: SessionApiClient (sabe falar com WAHA)
Não conhece: httpx, detalhes HTTP, ou como fazer requisições
"""

from typing import Any, Dict, List, Optional

from src.config import settings
from src.domain.interfaces.session_initializer import ISessionInitializer
from src.infrastructure.adapters.session_api_client import SessionApiClient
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
        logger.info("📦 WAHASessionInitializer inicializado")

    async def ensure_session_exists(
        self, session_name: str, config: Optional[Dict[str, Any]] = None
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
        # WAHA usa camelCase: "fullSync", não "full_sync"
        default_config = {
            "noweb": {"store": {"enabled": True, "fullSync": True}},
            "webhooks": [
                {
                    "url": settings.WEBHOOK_URL,
                    "events": ["message", "message.any", "message.ack", "session.status"],
                }
            ],
        }

        # Mergear com config customizada se fornecida
        if config:
            default_config.update(config)

        try:
            # Verificar se sessão existe
            existing_session = await self.api_client.get_session(session_name)

            if existing_session:
                logger.info(f"✅ Sessão {session_name} já existe")

                # Verificar se store está habilitado, fullSync=True e webhook configurado
                noweb_store = (
                    existing_session.get("config", {})
                    .get("noweb", {})
                    .get("store", {})
                )
                is_store_enabled = noweb_store.get("enabled", False)
                is_full_sync = noweb_store.get("fullSync", False)
                webhooks = (existing_session.get("config", {}).get("webhooks") or [])
                config_ok = is_store_enabled and is_full_sync and len(webhooks) > 0

                if not config_ok:
                    if not is_store_enabled:
                        logger.warning(f"⚠️ store.enabled=False em {session_name} — atualizando...")
                    if not is_full_sync:
                        logger.warning(f"⚠️ fullSync=False em {session_name} — atualizando...")
                    if not webhooks:
                        logger.warning(f"⚠️ Webhook não configurado em {session_name} — atualizando...")
                    return await self.api_client.update_session(session_name, default_config)

                logger.info(f"✅ Sessão {session_name}: store=True, fullSync=True, webhook OK")
                return existing_session

        except Exception as e:
            # Re-lançar erros de autenticação imediatamente — não tentar criar se autenticação falhou
            import httpx as _httpx
            if isinstance(e, _httpx.HTTPStatusError) and e.response.status_code in (401, 403):
                logger.error(f"🔐 Erro de autenticação com WAHA: {str(e)}")
                raise
            logger.warning(f"⚠️ Erro ao verificar sessão: {str(e)}")

        # Criar nova sessão
        logger.info(f"🆕 Criando nova sessão: {session_name}")
        return await self.api_client.create_session(session_name, default_config)

    async def get_session_status(self, session_name: str) -> Optional[Dict[str, Any]]:
        """Obter status de uma sessão"""
        return await self.api_client.get_session(session_name)

    async def list_sessions(self) -> List[Dict[str, Any]]:
        """Listar todas as sessões"""
        logger.info("📋 Listando todas as sessões")
        return await self.api_client.get_sessions()

    async def get_session_qr(self, session_name: str) -> Dict[str, Any]:
        """
        Obter QR code de uma sessão.

        Segue a documentação do WAHA:
        https://waha.devlike.pro/docs/how-to/sessions/#get-qr

        Args:
            session_name: Nome da sessão

        Returns:
            Dicionário com:
            - status: "SCAN_QR_CODE" ou outro status
            - qrcode: base64 encoded image (se disponível)
            - message: descrição
        """
        logger.info(f"📲 Obtendo QR code para sessão: {session_name}")

        # Obter status da sessão
        session_info = await self.api_client.get_session(session_name)
        if not session_info:
            logger.error(f"❌ Sessão {session_name} não encontrada")
            return {"status": "error", "message": f"Sessão {session_name} não encontrada"}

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

        # Se está esperando QR code, obter do WAHA
        if status == "SCAN_QR_CODE":
            # Tentar buscar o QR code direto do endpoint de autenticação do WAHA
            # GET /api/{session}/auth/qr?format=image com Accept: application/json
            try:
                qr_response = await self.api_client.get_qr_code(session_name)

                # Resposta esperada: { "mimetype": "image/png", "data": "base64..." }
                if isinstance(qr_response, dict):
                    if "data" in qr_response:
                        logger.info(f"✅ QR code obtido com sucesso para {session_name}")
                        return {
                            "status": "SCAN_QR_CODE",
                            "qrcode": qr_response["data"],
                            "mimetype": qr_response.get("mimetype", "image/png"),
                            "message": "QR Code obtido com sucesso - escaneie com seu celular",
                        }
                    else:
                        logger.warning(f"⚠️ Resposta do QR code não contém 'data': {qr_response}")
            except Exception as e:
                logger.warning(f"⚠️ Erro ao buscar QR code do endpoint: {e}")

            # Se não conseguiu via endpoint, retornar mensagem de espera
            logger.warning(f"⚠️ QR code ainda não disponível para {session_name}")
            return {
                "status": "SCAN_QR_CODE",
                "qrcode": None,
                "message": "Sessão em SCAN_QR_CODE - QR code será gerado em breve. Tente novamente em alguns segundos.",
            }

        # Se não está em SCAN_QR_CODE
        logger.info(f"Sessão {session_name} está em {status}, não precisa de QR code")
        return {
            "status": status,
            "qrcode": None,
            "message": f"Sessão não está em estado de scan. Status atual: {status}",
        }

    async def delete_session(self, session_name: str) -> bool:
        """Deletar uma sessão"""
        return await self.api_client.delete_session(session_name)
