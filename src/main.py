from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from src.presentation.controllers import (
    chat_controller,
    message_controller,
    session_controller,
    webhook_controller,
    cache_controller,
    auth_controller,
    websocket_controller
)
from src.middleware.error_handler import error_handler
from src.middleware.request_logger import request_logger
from src.logger import get_logger
from src.config import settings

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
GET /api/default/messages/5521990760676?limit=50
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
- **WebSocket** `/ws` - Conexão para eventos em tempo real (use `?client_id=` opcional)
- **Eventos:** Nova mensagem, status de entrega, mudanças de sessão
```javascript
const ws = new WebSocket('ws://localhost:8000/ws?client_id=dashboard');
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

 

@app.middleware("http")
async def add_error_handler(request: Request, call_next):
    return await error_handler(request, call_next)

@app.middleware("http")
async def add_request_logger(request: Request, call_next):
    return await request_logger(request, call_next)

# Configuração dinâmica de CORS
# - Se CORS_ORIGINS contiver "*", usa wildcard sem credenciais
# - Caso contrário, usa a lista configurada e permite credentials conforme setting
_cors_all = (len(settings.CORS_ORIGINS) == 1 and settings.CORS_ORIGINS[0] == "*") or ("*" in settings.CORS_ORIGINS)
_allow_origins = ["*"] if _cors_all else settings.CORS_ORIGINS
_allow_credentials = False if _cors_all else settings.CORS_ALLOW_CREDENTIALS

# CORS como middleware mais externo
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allow_origins,
    allow_credentials=_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
# Routers que NÃO têm /api nas rotas (adicionar prefixo)
app.include_router(chat_controller.router, prefix="/api")
app.include_router(message_controller.router, prefix="/api")

# Routers que JÁ têm /api nas rotas (sem prefixo adicional)
app.include_router(session_controller.router)  # Rotas: /api/sessions/...
app.include_router(cache_controller.router)    # Rotas: /api/cache/...
app.include_router(auth_controller.router)     # Prefix: /api/auth

# Routers de webhook e websocket (com /api)
app.include_router(webhook_controller.router, prefix="/api")  # Rotas: /api/webhook, /api/sessions, etc
app.include_router(websocket_controller.router, prefix="/api")  # Rotas: /api/ws

@app.on_event("startup")
async def startup_event():
    """Startup event: Initialize database, log environment variables and auto-start WAHA session."""
    import os
    from src.infrastructure.services.waha_auto_starter import start_waha_session_on_startup
    from src.infrastructure.database.mongodb import init_database
    from src.infrastructure.services.dependency_container import get_initialize_session_usecase, get_session_initializer
    
    logger.info("🚀 WPP API iniciando...")
    
    # Inicializar conexão com MongoDB
    try:
        await init_database()
        logger.info("✅ MongoDB conectado com sucesso")
    except Exception as e:
        logger.error(f"❌ Erro ao conectar MongoDB: {e}")
    
    logger.info("📋 Registrando variáveis de ambiente...")
    for k in sorted(os.environ.keys()):
        v = os.environ.get(k, "")
        logger.info(f"ENV {k}={v}")
    
    # Log específico para NGROK/Webhook
    ngrok_url = os.getenv("NGROK_PUBLIC_URL", "N/A")
    webhook_url = os.getenv("WEBHOOK_URL", "N/A")
    logger.info(f"🌐 NGROK_PUBLIC_URL={ngrok_url}")
    logger.info(f"🔗 WEBHOOK_URL (env)={webhook_url}")
    logger.info(f"🔗 WEBHOOK_URL (config)={settings.WEBHOOK_URL}")
    logger.info(f"🤖 WAHA_AUTO_START={settings.WAHA_AUTO_START}")
    
    # 🆕 Inicializar sessão com NOWEB store
    logger.info("🔐 Inicializando sessões com NOWEB store...")
    try:
        initializer = get_session_initializer()
        session_name = os.getenv("WAHA_SESSION_NAME", "default")
        
        logger.info(f"📦 Garantindo sessão '{session_name}' com NOWEB store habilitado...")
        result = await initializer.ensure_session_exists(
            session_name=session_name,
            config=None  # Usar config padrão
        )
        
        if result:
            store_enabled = (
                result.get("config", {})
                .get("noweb", {})
                .get("store", {})
                .get("enabled", False)
            )
            logger.info(f"✅ Sessão '{session_name}' inicializada - Store habilitado: {store_enabled}")
        else:
            logger.warning(f"⚠️ Falha ao inicializar sessão '{session_name}'")
            
    except Exception as e:
        logger.error(f"❌ Erro ao inicializar sessão: {e}", exc_info=True)
    
    logger.info("🤖 Iniciando auto-start da sessão WAHA...")
    from src.infrastructure.services.waha_auto_starter import start_waha_session_on_startup
    await start_waha_session_on_startup()


@app.on_event("shutdown")
async def shutdown_event():
    """Shutdown event: Close database connections"""
    from src.infrastructure.database.mongodb import close_database
    
    logger.info("🛑 WPP API encerrando...")
    
    try:
        await close_database()
        logger.info("📦 MongoDB desconectado")
    except Exception as e:
        logger.error(f"❌ Erro ao desconectar MongoDB: {e}")

@app.get("/health")
async def health_check():
    return {"status": "healthy"}# Force all
