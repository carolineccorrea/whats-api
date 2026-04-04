from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.config import settings
from src.logger import get_logger
from src.middleware.error_handler import error_handler
from src.middleware.request_logger import request_logger
from src.presentation.controllers import (
    auth_controller,
    cache_controller,
    chat_controller,
    message_controller,
    session_controller,
    webhook_controller,
    websocket_controller,
)

logger = get_logger(__name__)

app = FastAPI(
    title="WPP API - WhatsApp Proxy",
    version="2.2.0",
    description="""
🚀 **API Proxy para WhatsApp** com suporte completo a caching, WebSocket em tempo real e endpoints simplificados.

## 📩 **Endpoint de Mensagens Simplificado**
- **GET** `/api/{session}/messages/{phone_number}` — atalho que normaliza o id e chama a mesma origem que a WAHA: `GET /api/{session}/chats/{chatId}/messages` ([documentação Chats](https://waha.devlike.pro/docs/how-to/chats/))
- **Formato:** só dígitos (ex: `5521990760676`) ou `chatId` completo (`...@c.us`, `...@g.us`)
- **Normalização:** `...@s.whatsapp.net` → `...@c.us`, como na [documentação de chatId](https://waha.devlike.pro/docs/how-to/send-messages/)
- **Query:** `limit` (1–500, padrão 100), equivalente ao `limit` da WAHA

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
- **WebSocket** `/api/ws` - Conexão para eventos em tempo real (use `?client_id=` opcional)
- **Eventos:** Nova mensagem, status de entrega, mudanças de sessão (payload alinhado aos webhooks WAHA)
```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws?client_id=dashboard');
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
    contact={"name": "API Support", "email": "support@wpp-api.com"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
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
_cors_all = (len(settings.CORS_ORIGINS) == 1 and settings.CORS_ORIGINS[0] == "*") or (
    "*" in settings.CORS_ORIGINS
)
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
app.include_router(cache_controller.router)  # Rotas: /api/cache/...
app.include_router(auth_controller.router)  # Prefix: /api/auth

# Routers de webhook e websocket (com /api)
app.include_router(webhook_controller.router, prefix="/api")  # Rotas: /api/webhook
app.include_router(websocket_controller.router, prefix="/api")  # Rotas: /api/ws

# Webhook também na raiz para compatibilidade com WAHA que envia para /webhook
app.include_router(webhook_controller.router)  # Rotas: /webhook (fallback)


@app.on_event("startup")
async def startup_event():
    """Startup event: Initialize database, log environment variables and auto-start WAHA session."""
    import os

    from src.infrastructure.database.mongodb import init_database

    logger.info("🚀 WPP API iniciando...")

    # Inicializar conexão com MongoDB
    try:
        await init_database()
        logger.info("✅ MongoDB conectado com sucesso")

        # Inicializar repositório de dados do WhatsApp
        from src.infrastructure.repositories.whatsapp_data_repository import (
            init_whatsapp_data_repository,
        )

        await init_whatsapp_data_repository()
        logger.info("✅ WhatsApp Data Repository inicializado")
    except Exception as e:
        logger.error(f"❌ Erro ao conectar MongoDB: {e}")

    # Log de configuração relevante (sem expor segredos)
    _SENSITIVE = {"KEY", "SECRET", "TOKEN", "PASSWORD", "URI", "URL"}

    def _redact(k: str, v: str) -> str:
        if any(s in k.upper() for s in _SENSITIVE):
            return v[:4] + "***" if len(v) > 4 else "***"
        return v

    logger.info("📋 Configuração da aplicação:")
    for k in sorted(os.environ.keys()):
        v = os.environ.get(k, "")
        logger.debug(f"ENV {k}={_redact(k, v)}")

    logger.info(f"🌐 NGROK_PUBLIC_URL={os.getenv('NGROK_PUBLIC_URL', 'N/A')}")
    logger.info(f"🔗 WEBHOOK_URL={settings.WEBHOOK_URL}")
    logger.info(f"🤖 WAHA_AUTO_START={settings.WAHA_AUTO_START}")
    logger.info(f"🔧 WAHA_BASE_URL={settings.WAHA_BASE_URL}")
    logger.info(
        f"🔑 WAHA_API_KEY={'***' + settings.WAHA_API_KEY[-4:] if settings.WAHA_API_KEY else 'não configurada'}"
    )

    # Health check do Upstash Redis para MessageCacheRepository
    logger.info("📦 Validando conexão ao Upstash Redis...")
    if settings.UPSTASH_REDIS_REST_URL and settings.UPSTASH_REDIS_REST_TOKEN:
        try:
            from src.infrastructure.repositories.message_cache_repository import (
                get_message_cache_repository,
            )

            cache = get_message_cache_repository()
            if cache and cache._initialized and cache._redis:
                # PING na mesma thread do event loop (nunca asyncio.run dentro de startup async)
                await cache._redis.ping()
                logger.info(f"✅ Upstash Redis conectado: {settings.UPSTASH_REDIS_REST_URL}")
            else:
                logger.warning("⚠️ Upstash Redis não inicializado corretamente")
        except Exception as e:
            logger.warning(f"⚠️ Upstash Redis offline: {e}")
            logger.warning("   Cache de histórico não estará disponível")
    else:
        logger.warning("⚠️ UPSTASH_REDIS_REST_URL ou TOKEN não configurados")
        logger.warning("   MessageCacheRepository desabilitado - configure Upstash para ativar")

    # 🆕 Usar APENAS o auto-starter para gerenciar sessões
    # REMOVIDO: Inicialização duplicada via session_initializer causava conflitos
    # O auto_starter já faz tudo: verifica, cria, inicia e monitora a sessão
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
    return {"status": "healthy"}
