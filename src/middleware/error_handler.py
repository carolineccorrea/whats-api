from fastapi import Request
from fastapi.responses import JSONResponse
from src.domain.errors import WAHAError, ValidationError
from src.logger import get_logger
import traceback

logger = get_logger(__name__)

async def error_handler(request: Request, call_next):
    """Global error handling middleware"""
    try:
        return await call_next(request)
    
    except ValidationError as e:
        logger.warning(f"Validation error: {e.message}")
        return JSONResponse(
            status_code=e.status_code,
            content={
                "error": "Validation Error",
                "message": e.message,
                "details": e.details
            }
        )
    
    except WAHAError as e:
        logger.error(f"WAHA API error: {e.message}")
        return JSONResponse(
            status_code=e.status_code,
            content={
                "error": e.__class__.__name__,
                "message": e.message,
                "details": e.details
            }
        )
    
    except Exception as e:
        # Log unexpected errors with full traceback
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": "An unexpected error occurred",
                "details": {
                    "type": e.__class__.__name__,
                    "message": str(e)
                }
            }
        )