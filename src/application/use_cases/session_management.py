from typing import Any, Dict, List

from src.domain.interfaces.session_service import ISessionService


class SessionManagementUseCase:
    def __init__(self, session_service: ISessionService):
        self.session_service = session_service

    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self.session_service.create_session(session_data)

    async def list_sessions(self) -> List[Dict[str, Any]]:
        return await self.session_service.get_sessions()

    async def start_session(self, session_name: str) -> Dict[str, Any]:
        return await self.session_service.start_session(session_name)

    async def get_session_qr(self, session_name: str) -> Dict[str, Any]:
        return await self.session_service.get_session_qr(session_name)

    async def get_status(self) -> Dict[str, Any]:
        return await self.session_service.get_status()

    async def stop_session(self) -> Dict[str, Any]:
        return await self.session_service.stop_session()

    async def ping(self) -> Dict[str, Any]:
        return await self.session_service.ping()
