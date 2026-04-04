import logging
from typing import Any, Dict, List

from src.domain.interfaces.session_service import ISessionService
from src.infrastructure.adapters.waha_client import WAHAClient

logger = logging.getLogger(__name__)


class WAHASessionService(ISessionService):
    def __init__(self):
        self.client = WAHAClient()

    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.client.request("POST", "/api/sessions", session_data)

    async def get_sessions(self) -> List[Dict[str, Any]]:
        return await self.client.request("GET", "/api/sessions")

    async def start_session(self, session_name: str) -> Dict[str, Any]:
        return await self.client.request("POST", f"/api/sessions/{session_name}/start")

    async def get_session_qr(self, session_name: str) -> Dict[str, Any]:
        # Primeiro verificamos o status da sessão
        session_info = await self.client.request("GET", f"/api/sessions/{session_name}")
        status = session_info.get("status")

        logger.info(f"Session {session_name} status: {status}")

        # Se a sessão está parada, tenta iniciar automaticamente
        if status == "STOPPED":
            logger.info(f"Sessão {session_name} está STOPPED, iniciando automaticamente...")
            try:
                await self.client.request("POST", f"/api/sessions/{session_name}/start")
                # Aguarda um pouco e verifica novamente
                import asyncio

                await asyncio.sleep(5)
                session_info = await self.client.request("GET", f"/api/sessions/{session_name}")
                status = session_info.get("status")
                logger.info(f"Novo status após start: {status}")
            except Exception as e:
                logger.error(f"Erro ao iniciar sessão automaticamente: {e}")

        if status == "SCAN_QR_CODE":
            # Tenta buscar o QR code direto do endpoint de autenticação do WAHA
            # O WAHAClient já converte imagens para base64 automaticamente
            try:
                qr_response = await self.client.request("GET", f"/api/{session_name}/auth/qr")
                if isinstance(qr_response, dict) and "data" in qr_response:
                    return {
                        "status": "SCAN_QR_CODE",
                        "qrcode": qr_response["data"],
                        "message": "QR Code extraído com sucesso",
                    }
            except Exception as e:
                logger.error(f"Erro ao buscar QR code do endpoint de autenticação: {e}")

            # Fallback para o campo qrcode no objeto da sessão (comum em algumas versões)
            if "qrcode" in session_info:
                return {
                    "status": "SCAN_QR_CODE",
                    "qrcode": session_info["qrcode"],
                    "message": "QR Code extraído do objeto da sessão",
                }

            return {
                "status": "SCAN_QR_CODE",
                "message": "Sessão está em SCAN_QR_CODE mas o QR Code ainda não está disponível. Tente novamente em alguns segundos.",
            }

        return {
            "status": status,
            "message": f"Sessão não está em estado de scan. Status atual: {status}",
        }

    async def get_status(self) -> Dict[str, Any]:
        # WAHA não tem /api/status, usamos a lista de sessões
        return await self.client.request("GET", "/api/sessions")

    async def stop_session(self) -> Dict[str, Any]:
        return await self.client.request("POST", "/api/stop")

    async def ping(self) -> Dict[str, Any]:
        try:
            return await self.client.request(
                "GET", "/ping"
            )  # Note: endpoint is /ping, not /api/ping
        except Exception as e:
            logger.error(f"Error pinging WAHA: {e}")
            raise
