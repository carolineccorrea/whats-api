from fastapi import Request
import time
from src.logger import get_logger

logger = get_logger(__name__)

async def request_logger(request: Request, call_next):
    """Log request and response details"""
    # Generate request ID
    request_id = request.headers.get("X-Request-ID", str(time.time()))
    
    # Log request details
    logger.info(f"Request {request_id} started: {request.method} {request.url}")
    
    # Record start time
    start_time = time.time()
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration = time.time() - start_time
    
    # Log response details
    logger.info(
        f"Request {request_id} completed: {response.status_code} "
        f"({duration:.2f}s)"
    )
    
    # Add custom headers
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration:.2f}s"
    
    return response