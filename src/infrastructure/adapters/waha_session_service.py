from typing import Dict, Any, List
from src.domain.interfaces.session_service import ISessionService
from src.infrastructure.adapters.waha_client import WAHAClient
import logging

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
        response = await self.client.request("GET", f"/api/sessions/{session_name}")
        
        if response.get("status") == "SCAN_QR_CODE":
            if "qrcode" in response:
                return {"qrcode": response["qrcode"]}
            return {"message": "QR code not available. Check session status."}
        return {
            "message": f"Session is not in QR code scan state. Current state: {response.get('status')}"
        }

    async def get_status(self) -> Dict[str, Any]:
        return await self.client.request("GET", "/api/status")

    async def stop_session(self) -> Dict[str, Any]:
        return await self.client.request("POST", "/api/stop")

    async def ping(self) -> Dict[str, Any]:
        try:
            return await self.client.request("GET", "/ping")  # Note: endpoint is /ping, not /api/ping
        except Exception as e:
            logger.error(f"Error pinging WAHA: {e}")
            raise