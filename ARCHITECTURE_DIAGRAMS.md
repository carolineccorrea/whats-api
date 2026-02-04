# 🏗️ Estrutura de Camadas - Visualização

## Arquitetura em Camadas (Clean Architecture)

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                       │
│                    📱 PRESENTATION LAYER                             │
│                         (Controllers)                                │
│                                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │
│  │chat_controller   message_      │session_        │               │
│  │controller        controller   controller     ...│               │
│  └──────────────┘  └──────────────┘  └──────────────┘               │
│                                                                       │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ Orquestração
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                                                                       │
│              🎯 APPLICATION LAYER (Use Cases)                        │
│                  Lógica de Negócio Centralizada                      │
│                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │GetChatsUseCase   │  │GetChatMessages   │  │SendMessageUseCase│  │
│  └──────────────────┘  │UseCase           │  └──────────────────┘  │
│                         └──────────────────┘                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │GetChatsDetailed  │  │GetChatPictureUs  │  │SessionManagement │  │
│  │UseCase           │  │eCase             │  │UseCase           │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                       │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │        GetChatsWithMessagesUseCase (Novo!)                     │ │
│  │  - Paginação inteligente                                       │ │
│  │  - Carregamento paralelo de mensagens                          │ │
│  │  - Ordenação customizável                                      │ │
│  │  - Tratamento centralizado de erros                            │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                       │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ Delegação
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                                                                       │
│                🌐 DOMAIN LAYER (Interfaces)                          │
│                     Contrato de Serviços                             │
│                                                                       │
│  ┌──────────────────────────┐  ┌──────────────────────────────┐    │
│  │  IWhatsAppService        │  │  IMessageService             │    │
│  │  - get_chats()           │  │  - send_text()               │    │
│  │  - get_chats_detailed()  │  │  - send_image()              │    │
│  │  - get_messages()        │  │  - send_file()               │    │
│  │  - get_chat_picture()    │  │  - send_voice()              │    │
│  └──────────────────────────┘  └──────────────────────────────┘    │
│                                                                       │
│  ┌──────────────────────────┐  ┌──────────────────────────────┐    │
│  │  ICacheService           │  │  ISessionService             │    │
│  │  - get()                 │  │  - create_session()          │    │
│  │  - set()                 │  │  - get_status()              │    │
│  │  - delete()              │  │  - delete_session()          │    │
│  └──────────────────────────┘  └──────────────────────────────┘    │
│                                                                       │
└───────────────────────────┬─────────────────────────────────────────┘
                            │ Implementação
                            │
┌───────────────────────────▼─────────────────────────────────────────┐
│                                                                       │
│           🔧 INFRASTRUCTURE LAYER (Adapters & Services)              │
│                      Detalhes de Implementação                       │
│                                                                       │
│  ┌──────────────────────────────────────┐                           │
│  │  WAHAService (Adapter)               │                           │
│  │  ├─ Implementa IWhatsAppService      │                           │
│  │  ├─ get_chats_detailed()             │                           │
│  │  ├─ get_chats_with_messages()        │                           │
│  │  ├─ get_messages()                   │                           │
│  │  ├─ get_chat_picture()               │                           │
│  │  └─ _request_with_retry()            │                           │
│  └──────────────────────────────────────┘                           │
│                                                                       │
│  ┌──────────────────────────────────────┐                           │
│  │  WAHAClient (HTTP Client)            │                           │
│  │  ├─ Requisições HTTP para WAHA API   │                           │
│  │  ├─ Tratamento de erros              │                           │
│  │  ├─ Retry com exponential backoff    │                           │
│  │  └─ Logging detalhado                │                           │
│  └──────────────────────────────────────┘                           │
│                                                                       │
│  ┌──────────────────────────────────────┐                           │
│  │  Cache Services                      │                           │
│  │  ├─ MemoryCache (Local)              │                           │
│  │  ├─ RedisCache (Distribuído)         │                           │
│  │  └─ HybridCache (Combo)              │                           │
│  └──────────────────────────────────────┘                           │
│                                                                       │
│  ┌──────────────────────────────────────┐                           │
│  │  Database & Repositories             │                           │
│  │  ├─ MongoDB Connection               │                           │
│  │  ├─ UserRepository                   │                           │
│  │  └─ SessionRepository                │                           │
│  └──────────────────────────────────────┘                           │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Fluxo de Dados - Exemplo: GetChatsWithMessages

```
┌─────────────────────────────────────────────────────────────────┐
│                   HTTP REQUEST                                   │
│  GET /api/chats/with-messages?page=0&page_size=20&msg_count=5  │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────────┐
        │   FastAPI Router           │
        │   └─ Validação de params   │
        └────────────┬───────────────┘
                     │
                     ▼
    ┌───────────────────────────────────┐
    │  chat_controller                   │
    │  .get_chats_with_messages_endpoint │
    │  └─ Recebe params validados        │
    └────────────┬──────────────────────┘
                 │
                 ▼
    ┌──────────────────────────────────────────┐
    │ GetChatsWithMessagesUseCase               │
    │ .execute(...)                            │
    │ ├─ Log: "Iniciando..."                  │
    │ └─ Delegação para WAHAService            │
    └────────────┬─────────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────────────┐
    │ WAHAService                                     │
    │ .get_chats_with_messages(...)                  │
    │                                                 │
    │ 1. get_chats_detailed()  ◄─ Usa cache         │
    │    └─ Busca/ordena chats                       │
    │                                                 │
    │ 2. Calcula paginação                           │
    │    ├─ start_idx = page * page_size             │
    │    └─ end_idx = start_idx + page_size          │
    │                                                 │
    │ 3. asyncio.gather() - Busca paralela          │
    │    ├─ Chat 1 ─┐                                │
    │    ├─ Chat 2 ─┼─ Todas em paralelo             │
    │    ├─ Chat 3 ─┤  (muito mais rápido!)          │
    │    └─ Chat N ─┘                                │
    │       └─ Cada uma chama WAHAClient             │
    │          GET /api/default/chats/{id}/messages  │
    │                                                 │
    │ 4. Montagem da resposta                       │
    │    └─ { status, data, pagination, ... }       │
    └────────────┬─────────────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────┐
    │ GetChatsWithMessagesUseCase            │
    │ └─ Log: "✅ Completado com sucesso"    │
    │    Retorna resultado                   │
    └────────────┬───────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────┐
    │ chat_controller                        │
    │ └─ Retorna resultado do use case       │
    └────────────┬───────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────┐
    │     FastAPI Response Serialization     │
    │     (JSONEncoder)                      │
    └────────────┬───────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────┐
│          HTTP RESPONSE 200               │
│  {                                       │
│    "status": "success",                  │
│    "data": [...],                        │
│    "pagination": {...},                  │
│    "sort_by": "smart",                   │
│    "order": "desc"                       │
│  }                                       │
└─────────────────────────────────────────┘
```

## Independência Entre Camadas

```
┌─────────────────────────────────────────────────────────────────┐
│  PRESENTATION não conhece                                        │
│  - Como funciona GET_CHATS_DETAILED_USECASE internamente        │
│  - Detalhes de conexão WAHA                                      │
│  - Tipo de cache utilizado                                       │
│                                                                   │
│  Conhece apenas:                                                 │
│  - Interface pública: async execute(...)                         │
│  - Estrutura de resposta esperada                                │
└─────────────────────────────────────────────────────────────────┘
                            △
                            │
                     Dependência Invertida
                            │
                            ▽
┌─────────────────────────────────────────────────────────────────┐
│  USE CASE LAYER não conhece                                      │
│  - FastAPI/HTTP details                                          │
│  - Qual controlador está chamando                                │
│  - Estrutura de requisição HTTP                                  │
│                                                                   │
│  Conhece apenas:                                                 │
│  - Interface IWhatsAppService                                    │
│  - Lógica de negócio pura                                        │
└─────────────────────────────────────────────────────────────────┘
                            △
                            │
                     Dependência Invertida
                            │
                            ▽
┌─────────────────────────────────────────────────────────────────┐
│  INFRASTRUCTURE não conhece                                      │
│  - Que é um use case que a chama                                │
│  - HTTP requests                                                 │
│  - Controllers                                                   │
│                                                                   │
│  Conhece apenas:                                                 │
│  - Implementação técnica (WAHA API, Redis, MongoDB)              │
│  - Como fazer requisições HTTP                                   │
│  - Como gerenciar cache                                          │
└─────────────────────────────────────────────────────────────────┘
```

## Benefício: Facilidade de Teste

```python
# ✅ FÁCIL MOCKAR - Com Use Cases

def test_get_chats_detailed_success():
    # Criar mock do serviço
    mock_service = Mock(spec=IWhatsAppService)
    mock_service.get_chats_detailed.return_value = [
        {"id": "1", "name": "Chat 1"},
        {"id": "2", "name": "Chat 2"}
    ]
    
    # Criar use case com mock
    usecase = GetChatsDetailedUseCase(mock_service)
    
    # Executar
    result = await usecase.execute(session="test")
    
    # Verificar
    assert len(result) == 2
    assert result[0]["name"] == "Chat 1"
    mock_service.get_chats_detailed.assert_called_once()


# ❌ DIFÍCIL MOCKAR - Sem Use Cases (Antes)
# Teria que mockar múltiplas chamadas diretas
# Lógica espalhada em múltiplos arquivos
# Acoplamento entre testes e implementação
```

## Evolução do Projeto

```
v1: Sem Use Cases (Monolítico)
├─ Controllers
└─ Services
   ├─ Acoplado
   ├─ Difícil de testar
   └─ Lógica espalhada

v2: Com Use Cases (Limpo) ← VOCÊ ESTÁ AQUI ✨
├─ Controllers
├─ Use Cases ← Orquestração centralizada
├─ Domain (Interfaces)
└─ Infrastructure (Implementação)
   ├─ Desacoplado
   ├─ Fácil de testar
   ├─ Lógica organizada
   └─ Pronto para escalar

v3: Com DTOs e Validação (Futuro)
├─ Controllers
├─ DTOs (Data Transfer Objects)
├─ Validators
├─ Use Cases
├─ Domain
└─ Infrastructure
   ├─ Ainda mais robusto
   ├─ Type-safe garantido
   ├─ Validação centralizada
   └─ Fácil onboarding
```

---

**Visualização criada em: 04 de fevereiro de 2026** ✨
