from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from src.presentation.controllers import (
    chat_controller,
    message_controller,
    session_controller,
    webhook_controller,
    cache_controller
)
from src.middleware.error_handler import error_handler
from src.middleware.request_logger import request_logger
from src.logger import get_logger
from src.config import settings

# Configure logger
logger = get_logger(__name__)

app = FastAPI(
    title="WPP API",
    version="2.1.0",
    description="""
🚀 API para proxy do WhatsApp com suporte a caching e comunicação em tempo real.

## 📡 WebSocket em Tempo Real
- **Endpoint:** `/ws`
- **Funcionalidade:** Recebe mensagens e eventos automaticamente
- **Como usar:** 
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Nova mensagem:', data);
};
```

## 🔄 Webhook do WAHA
- **Endpoint:** `/webhook`
- **Método:** POST
- **Eventos suportados:** `message`, `message.status`, `session.status`, `group.join`, `group.leave`

## 💬 Endpoints de Chat
- `/api/chats`: Lista todos os chats
- `/api/{session}/chats`: Lista chats por sessão
- `/api/{session}/chats/pictures`: Obtém fotos dos chats

## ⚡ Cache System
- `/api/cache/health`: Verifica saúde do cache
- `/api/cache/stats`: Estatísticas do cache
- **Suporte:** In-memory e Redis

## 🎯 Benefícios
- ✅ Mensagens em tempo real via WebSocket
- ✅ Sem necessidade de polling
- ✅ Cache otimizado para imagens
- ✅ Suporte a múltiplas sessões

Atualizado em 12/10/2025 com WebSocket e sistema de cache implementados.
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    version="2.1.0",
    contact={
        "name": "API Support",
        "email": "support@wpp-api.com"
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT"
    }
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,  # Configured via environment variables
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Add custom middlewares
@app.middleware("http")
async def add_error_handler(request: Request, call_next):
    return await error_handler(request, call_next)

@app.middleware("http")
async def add_request_logger(request: Request, call_next):
    return await request_logger(request, call_next)

# Include routers
app.include_router(chat_controller.router)
app.include_router(message_controller.router)
app.include_router(session_controller.router)
app.include_router(webhook_controller.router)
app.include_router(cache_controller.router)

@app.on_event("startup")
async def startup_event():
    """Log all environment variables on startup."""
    import os
    logger.info("Application starting. Logging all environment variables.")
    
    for k in sorted(os.environ.keys()):
        v = os.environ.get(k, "")
        logger.info(f"ENV {k}={v}")

@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy"}