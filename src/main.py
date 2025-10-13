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
    title="WPP API - WhatsApp Proxy",
    version="2.2.0",
    description="""
🚀 **API Proxy para WhatsApp** com suporte completo a caching, WebSocket em tempo real e endpoints simplificados.

## 📩 **NOVO! Endpoint de Mensagens Simplificado**
- **GET** `/api/{session}/messages/{phone_number}` - Obtém mensagens de um chat
- **Formato simplificado:** Use apenas o número (ex: `5521990760676`) 
- **Compatível:** Ainda aceita o formato antigo com `@c.us`
- **Parâmetros:** `?limit=100` (padrão: 100 mensagens)

### Exemplo de Uso:
```bash
# Novo formato (recomendado)
GET /api/default/messages/5521990760676?limit=50

# Formato antigo (ainda funciona)
GET /api/default/messages/5521990760676@c.us?limit=50
```

## 📤 **Envio de Mensagens**
- **POST** `/api/sendText` - Envia texto simples
- **POST** `/api/sendImage` - Envia imagens via URL
- **POST** `/api/sendFile` - Envia arquivos via URL
- **POST** `/api/sendButtons` - Envia mensagens com botões interativos
- **POST** `/api/sendVoice` - Envia mensagens de áudio
- **POST** `/api/sendVideo` - Envia vídeos
- **POST** `/api/sendLocation` - Envia localização

## 💬 **Gestão de Chats**
- **GET** `/api/chats` - Lista todos os chats da sessão padrão
- **GET** `/api/{session}/chats` - Lista chats de uma sessão específica
- **GET** `/api/{session}/chats/pictures` - Obtém fotos de perfil dos chats
- **GET** `/api/{session}/chats/{chat_id}/picture` - Foto de um chat específico

## 📡 **WebSocket Tempo Real**
- **WebSocket** `/ws/{client_id}` - Conexão para eventos em tempo real
- **Eventos:** Nova mensagem, status de entrega, mudanças de sessão
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/dashboard');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Evento recebido:', data.event, data.payload);
};
```

## 🔄 **Webhook Integration**
- **POST** `/webhook` - Recebe eventos do WAHA
- **Eventos suportados:** `message`, `message.status`, `session.status`, `group.join`, `group.leave`
- **Automaticamente repassado via WebSocket**

## ⚡ **Sistema de Cache Avançado**
- **GET** `/api/cache/health` - Status de saúde do cache
- **GET** `/api/cache/stats` - Estatísticas e métricas de uso
- **Suporte:** In-Memory (desenvolvimento) e Redis (produção)
- **Otimizado para:** Fotos de perfil, dados de chat, status de sessão

## 🎯 **Principais Benefícios**
- ✅ **URLs Simplificadas** - Não precisa mais do `@c.us`
- ✅ **Tempo Real** - WebSocket para eventos instantâneos  
- ✅ **Cache Inteligente** - Performance otimizada
- ✅ **Multi-sessão** - Suporte a múltiplas sessões WhatsApp
- ✅ **Retrocompatível** - Formatos antigos ainda funcionam
- ✅ **Documentação Completa** - Swagger/OpenAPI detalhado

**Versão 2.2.0** - Atualizado em 13/10/2025 com endpoints simplificados e documentação melhorada.
    """,
    docs_url="/docs",
    redoc_url="/redoc",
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
    """Startup event: Log environment variables and auto-start WAHA session."""
    import os
    from src.services.waha_auto_starter import start_waha_session_on_startup
    
    logger.info("🚀 WPP API iniciando...")
    
    # Log environment variables
    logger.info("📋 Registrando variáveis de ambiente...")
    for k in sorted(os.environ.keys()):
        v = os.environ.get(k, "")
        logger.info(f"ENV {k}={v}")
    
    # Auto-start WAHA session
    logger.info("🤖 Iniciando auto-start da sessão WAHA...")
    await start_waha_session_on_startup()

@app.get("/health")
async def health_check():
    """Simple health check endpoint"""
    return {"status": "healthy"}