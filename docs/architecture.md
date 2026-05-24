# Arquitetura do Sistema

> Para decisões de arquitetura detalhadas com contexto e trade-offs, consulte [spec/ADR.md](../spec/ADR.md).  
> Para o modelo de domínio completo, consulte [spec/DOMAIN_SPEC.md](../spec/DOMAIN_SPEC.md).

## Visão Geral

O WPP API é um **broker/proxy** entre clientes externos e o WAHA (WhatsApp HTTP API). Segue **Clean Architecture** com separação clara de responsabilidades entre camadas.

```
┌──────────────────────────────────────────────────────────────┐
│  Cliente externo / Dashboard                                  │
│  (REST HTTP ou WebSocket)                                     │
└──────────────────────┬───────────────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────────────┐
│  WPP API (este sistema)                                       │
│                                                              │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │Presentation │→ │  Application  │→ │     Domain        │  │
│  │(FastAPI)    │  │(Use Cases)    │  │(entities,         │  │
│  │controllers  │  │               │  │ interfaces,       │  │
│  │middleware   │  │               │  │ validators)       │  │
│  └─────────────┘  └──────────────┘  └────────┬──────────┘  │
│                                               │ implementa  │
│  ┌────────────────────────────────────────────▼──────────┐  │
│  │  Infrastructure                                        │  │
│  │  adapters/ · cache/ · database/ · websocket/          │  │
│  └────────────────────────────────────────────────────────┘  │
└──────────────────────┬───────────────────────────────────────┘
                       │ HTTP
           ┌───────────▼──────────┐
           │        WAHA          │
           │  (WhatsApp engine)   │
           └──────────────────────┘
```

## Estrutura de Camadas

### Domain (Domínio)
- **Localização**: `src/domain/`
- **Dependências**: Nenhuma (camada mais interna)

| Componente | Responsabilidade |
|---|---|
| `entities/` | Chat, User — entidades com identidade |
| `interfaces/` | Protocolos/contratos para todos os serviços externos |
| `models.py` | Contact, Message, Button, SessionInfo, WebhookEvent |
| `errors.py` | WAHAError, ValidationError e subclasses |
| `validators.py` | MessageValidator, SessionValidator, WebhookValidator |
| `utils/waha_chat_id.py` | Normalização de chatId |

### Application (Aplicação)
- **Localização**: `src/application/`
- **Dependências**: Domain apenas

Use cases implementados:
- `SendMessageUseCase` — delega para `IMessageService`
- `GetChatsUseCase`, `GetChatsDetailedUseCase`, `GetChatsWithMessagesUseCase`
- `GetChatPictureUseCase`, `GetAllChatPicturesUseCase`
- `GetChatMessagesUseCase`
- `GetContactHistoryUseCase`, `GetContactsDataUseCase`
- `DeduplicateContactsUseCase`
- `InitializeSessionUseCase`
- `WebhookEventHandler` — roteamento e broadcast de eventos

### Infrastructure (Infraestrutura)
- **Localização**: `src/infrastructure/`
- **Dependências**: Domain (implementa interfaces)

| Subpasta | Conteúdo |
|---|---|
| `adapters/` | WAHAClient, WAHAService, WAHAMessageService, HttpxClient, SessionApiClient |
| `cache/` | MemoryCache, RedisCache, HybridCache, CacheFactory, MessageHistoryCache |
| `database/` | MongoDB (Motor async) |
| `repositories/` | MessageCacheRepository, UserRepository, WhatsAppDataRepository |
| `services/` | AuthService, DependencyContainer (IoC), WAHAAutoStarter |
| `websocket/` | WebSocketManager (broadcast para clientes conectados) |

### Presentation (Apresentação)
- **Localização**: `src/presentation/`
- **Dependências**: Application

Controllers FastAPI:
- `auth_controller` — login, register
- `session_controller` — start, stop, status
- `message_controller` — sendText, sendImage, sendFile, etc.
- `chat_controller` — chats, pictures
- `webhook_controller` — `/webhook` (POST), `/webhook-status`
- `websocket_controller` — `/ws`
- `cache_controller` — health, stats
- `user_controller` — CRUD de usuários

Middlewares:
- `error_handler` — captura WAHAError, ValidationError, exceções genéricas
- `request_logger` — loga método, path, status, duração
- `auth_middleware` — JWT + X-API-Key
- `webhook_auth` — validação do WEBHOOK_SECRET

## Fluxo de Dependências

```
Presentation → Application → Domain ← Infrastructure
                                ↑
                                └── implementa interfaces
```

## Fluxo de um Evento Webhook

```
WAHA POST /api/webhook
    ↓
webhook_controller (retorna 200 imediatamente)
    ↓ asyncio.create_task()
_process_webhook_background()
    ↓
WebhookEventHandler.handle_event()
    ├─ _handle_message() → salva no MongoDB via WhatsAppDataRepository
    ├─ _handle_message_status() → log
    └─ _handle_session_status() → log
    ↓
websocket_manager.broadcast_json(event_data)
    ↓
Todos os clientes WebSocket conectados recebem o evento
```

## Tecnologias Principais

| Tecnologia | Versão | Papel |
|---|---|---|
| Python | ≥ 3.11 | Runtime |
| FastAPI | latest | Framework web async |
| uvicorn | latest | ASGI server |
| httpx | latest | HTTP client async |
| Motor | ≥ 3.0 | MongoDB async driver |
| redis-py | ≥ 4.5 | Redis client |
| upstash-redis | ≥ 0.15 | Redis REST (serverless) |
| python-jose | ≥ 3.3 | JWT |
| passlib + bcrypt | latest | Hash de senha |
| WAHA | 2025.x | Engine WhatsApp |
| Redis | 7.x | Cache distribuído |
| MongoDB | 6.x | Persistência |
| Docker Compose | 3.x | Orquestração local |
| Terraform | latest | IaC (cloud) |

## Padrões de Design

| Padrão | Onde aplicado |
|---|---|
| Repository | `repositories/` — abstrai acesso a dados |
| Adapter | `adapters/` — isola o cliente WAHA |
| Factory | `cache_factory.py` — seleciona implementação de cache |
| Dependency Injection | `dependency_container.py` + FastAPI `Depends` |
| Double-checked Locking | `webhook_controller._ensure_data_repository()` |
| Strategy | Cache: Memory / Redis / Hybrid intercambiáveis |
