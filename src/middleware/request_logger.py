from fastapi import Request
import time
from src.logger import get_logger

logger = get_logger(__name__)

async def request_logger(request: Request, call_next):
    """Log request and response details"""
    # Skip WebSocket requests - eles não passam por middleware HTTP
    if request.scope.get("type") == "websocket":
        return await call_next(request)
    
    request_id = request.headers.get("X-Request-ID", str(time.time()))
    logger.info(f"Request {request_id} started: {request.method} {request.url}")
    
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    logger.info(
        f"Request {request_id} completed: {response.status_code} "
        f"({duration:.2f}s)"
    )
    
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration:.2f}s"
    
    return response