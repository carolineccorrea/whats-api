from fastapi import Request
from fastapi.responses import JSONResponse
from src.domain.errors import WAHAError, ValidationError
from src.logger import get_logger
import traceback
import json as json_module

logger = get_logger(__name__)

async def error_handler(request: Request, call_next):
    """Global error handling middleware"""
    # Skip WebSocket requests - eles têm tratamento próprio
    if request.scope.get("type") == "websocket":
        return await call_next(request)
    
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
    
    except json_module.JSONDecodeError as e:
        logger.warning(f"JSON decode error no webhook: {str(e)}")
        return JSONResponse(
            status_code=400,
            content={
                "error": "JSON Inválido",
                "message": "O corpo da requisição contém JSON mal formatado",
                "detail": str(e)
            }
        )
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Tenta extrair mensagem amigável de erros aninhados
        msg = str(e)
        import re, json
        if re.match(r"^\d{3}: ", msg):
            msg = msg[msg.find(": ") + 2:]
        try:
            err_obj = json.loads(msg)
            if isinstance(err_obj, dict):
                if "exception" in err_obj and "message" in err_obj["exception"]:
                    msg = err_obj["exception"]["message"]
                elif "message" in err_obj:
                    msg = err_obj["message"]
        except:
            pass
            
        return JSONResponse(
            status_code=500,
            content={
                "error": "Erro interno do servidor",
                "message": "Ocorreu um erro inesperado. Por favor, tente novamente mais tarde."
            }
        )