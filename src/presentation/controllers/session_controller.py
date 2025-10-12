from fastapi import APIRouter, Request, HTTPException
from src.application.use_cases.session_management import SessionManagementUseCase
from src.infrastructure.adapters.waha_session_service import WAHASessionService
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["sessions"])

# Initialize services
session_service = WAHASessionService()

# Initialize use cases
session_management = SessionManagementUseCase(session_service)

@router.post("/sessions")
async def create_session(request: Request):
    """Create a new session in WAHA"""
    data = await request.json()
    return await session_management.create_session(data)

@router.get("/sessions")
async def get_sessions():
    """List all WAHA sessions"""
    return await session_management.list_sessions()

@router.post("/sessions/{session_name}/start")
async def start_specific_session(session_name: str):
    """Start a specific session in WAHA"""
    return await session_management.start_session(session_name)

@router.get("/sessions/{session_name}/qr")
async def get_session_qr(session_name: str):
    """Get QR code to authenticate a specific session"""
    return await session_management.get_session_qr(session_name)

@router.get("/status")
async def get_status():
    """Get WAHA session status"""
    return await session_management.get_status()

@router.post("/start")
async def start_session(request: Request):
    """Start WAHA session"""
    data = await request.json()
    return await session_management.start_session(data.get("session", "default"))

@router.post("/stop")
async def stop_session():
    """Stop WAHA session"""
    return await session_management.stop_session()

@router.get("/ping")
async def ping():
    """Check if WAHA is responding"""
    try:
        return await session_management.ping()
    except Exception as e:
        logger.error(f"Error pinging WAHA: {e}")
        raise HTTPException(status_code=500, detail=f"Error pinging WAHA: {str(e)}")