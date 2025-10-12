from typing import Optional, Any, Dict

class WAHAError(Exception):
    """Base error class for WAHA API related errors"""
    def __init__(
        self, 
        message: str, 
        status_code: int = 500, 
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

class WAHASessionError(WAHAError):
    """Error related to WAHA session operations"""
    pass

class WAHAMessageError(WAHAError):
    """Error related to WAHA message operations"""
    pass

class WAHAChatError(WAHAError):
    """Error related to WAHA chat operations"""
    pass

class WAHAConnectionError(WAHAError):
    """Error related to WAHA connection issues"""
    pass

class ValidationError(WAHAError):
    """Error related to input validation"""
    def __init__(self, message: str, field: str, value: Any):
        super().__init__(
            message=message,
            status_code=400,
            details={
                "field": field,
                "value": value
            }
        )