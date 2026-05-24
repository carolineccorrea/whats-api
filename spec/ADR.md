# WPP API — Architecture Decision Records (ADRs)

> **Última revisão**: 2026-05-23  

---

## ADR-001 — Clean Architecture com 4 Camadas

**Status**: Aceito  
**Data**: 2025-10

### Contexto
O sistema é um broker entre clientes externos e WAHA. Precisa ser testável, extensível e ter dependências externas (WAHA, Redis, MongoDB) substituíveis sem impacto no núcleo de negócio.

### Decisão
Adotar **Clean Architecture** com 4 camadas explícitas:

```
┌─────────────────────────────────┐
│  Presentation (FastAPI routes)  │
│  src/presentation/              │
├─────────────────────────────────┤
│  Application (Use Cases)        │
│  src/application/               │
├─────────────────────────────────┤
│  Infrastructure (adapters, DB)  │
│  src/infrastructure/            │
├─────────────────────────────────┤
│  Domain (entities, interfaces)  │
│  src/domain/                    │
└─────────────────────────────────┘

Regra de Dependência: cada camada só depende das camadas abaixo dela.
Infrastructure implementa as interfaces definidas em Domain.
```

### Consequências
- ✅ Infraestrutura substituível (ex: trocar MongoDB por PostgreSQL sem alterar use cases)
- ✅ Domínio 100% testável sem mocks de infraestrutura
- ⚠️ Mais arquivos/boilerplate para operações simples

---

## ADR-002 — FastAPI como Framework Web

**Status**: Aceito  
**Data**: 2025-10

### Contexto
O sistema é predominantemente I/O-bound (chamadas HTTP para WAHA, Redis, MongoDB). WebSocket é requisito essencial.

### Decisão
Usar **FastAPI** + **uvicorn** com suporte nativo a:
- async/await em todos os handlers
- WebSocket nativo
- OpenAPI/Swagger automático
- Pydantic para validação

### Alternativas consideradas
- Flask: síncrono por padrão, WebSocket requer extensões
- Django: overhead desnecessário para API pura

### Consequências
- ✅ Alta concorrência para I/O-bound sem threads extras
- ✅ Documentação interativa automática em `/docs`
- ⚠️ `@app.on_event` depreciado — migrar para `lifespan` handler (ver pendências)

---

## ADR-003 — Redis como Cache Principal com Fallback In-Memory

**Status**: Aceito  
**Data**: 2025-10

### Contexto
Dados de chat (listas, fotos de perfil) são consultados com alta frequência mas mudam raramente. Chamadas repetidas ao WAHA aumentam latência e carga.

### Decisão
Implementar **cache em 3 camadas**:
1. `MemoryCache` — dict Python com TTL manual (dev/fallback)
2. `RedisCache` — Redis TCP com `REDIS_URL` (produção)
3. `HybridCache` — tenta Redis; em falha, usa MemoryCache automaticamente

A `CacheFactory` (`src/infrastructure/cache/cache_factory.py`) seleciona a implementação com base nas variáveis de ambiente.

### TTLs definidos
| Dado | TTL |
|---|---|
| Lista de chats | 60s |
| Foto de perfil | 300s (5 min) |
| Status de sessão | 30s |

### Consequências
- ✅ Sistema funcional mesmo sem Redis (dev sem Docker)
- ✅ Cache compartilhado entre múltiplas instâncias em produção
- ⚠️ Dados podem ficar desatualizados até expirar o TTL

---

## ADR-004 — Webhook com Processamento Assíncrono em Background

**Status**: Aceito  
**Data**: 2025-10

### Contexto
O WAHA implementa política de retry (até 15 tentativas, backoff exponencial). Se o endpoint `/webhook` demorar a responder, o WAHA interpreta como falha e reenvía o evento, causando processamento duplicado.

### Decisão
O handler `/webhook` retorna `200 OK` imediatamente após deserializar o JSON. O processamento real (salvar no MongoDB, broadcast WebSocket) ocorre via `asyncio.create_task()`.

```python
asyncio.create_task(_process_webhook_background(event_data))
return {"status": "ok"}
```

O `_data_repository` é inicializado lazily com double-checked locking usando `asyncio.Lock()` para evitar race conditions na primeira requisição.

### Consequências
- ✅ Sem retries desnecessários do WAHA
- ✅ Latência do endpoint < 50ms
- ⚠️ Erros de processamento não chegam ao WAHA (apenas logados)
- ⚠️ Em shutdown abrupto, tarefas em background podem ser perdidas

---

## ADR-005 — MongoDB como Banco de Dados Principal

**Status**: Aceito  
**Data**: 2025-10

### Contexto
Mensagens WhatsApp têm estrutura variável (tipos: texto, mídia, localização, botões). Um schema rígido exigiria constantes migrações a cada novo tipo.

### Decisão
Usar **MongoDB** via **Motor** (driver assíncrono) para persistência de mensagens e usuários.

### Consequências
- ✅ Schema flexível para diferentes tipos de mensagem
- ✅ Native async com Motor
- ⚠️ MongoDB offline não deve impedir o funcionamento do broker (degradação graciosa implementada)

---

## ADR-006 — Injeção de Dependências via FastAPI Depends

**Status**: Aceito  
**Data**: 2025-10

### Contexto
Os use cases precisam receber implementações concretas de interfaces sem criar acoplamento direto.

### Decisão
Usar `@lru_cache` para singletons de serviços + `Depends()` do FastAPI para injetar nos use cases.

```python
@lru_cache(maxsize=1)
def get_whatsapp_service() -> WAHAService: ...

def get_chats_usecase(
    service: WAHAService = Depends(get_whatsapp_service)
) -> GetChatsUseCase:
    return GetChatsUseCase(service)
```

### Consequências
- ✅ Testável via override de dependências (`app.dependency_overrides`)
- ✅ Singletons garantidos sem gerenciamento manual de estado global
- ⚠️ `lru_cache` não é reiniciado entre testes sem limpeza explícita

---

## ADR-007 — Autenticação Dual: JWT + API Key

**Status**: Aceito  
**Data**: 2025-10

### Contexto
Dois tipos de cliente: usuários humanos (dashboard) e integrações machine-to-machine (sistemas externos).

### Decisão
Suportar dois mecanismos:
- **JWT Bearer** para clientes interativos (validade configurável, padrão 1440 min)
- **X-API-Key** header para integrações M2M

O middleware de autenticação (`src/middleware/auth_middleware.py`) verifica ambos.

### Consequências
- ✅ Flexibilidade para diferentes tipos de cliente
- ⚠️ API Key sem rotação automática — requer gestão manual

---

## ADR-008 — Upstash Redis como Alternativa ao Redis TCP

**Status**: Aceito  
**Data**: 2025-10

### Contexto
Em ambientes serverless (Vercel, AWS Lambda), Redis TCP não é viável pois conexões persistentes não são mantidas entre invocações.

### Decisão
Suportar **Upstash Redis REST API** como alternativa ao Redis TCP. A `CacheFactory` prioriza Upstash se `UPSTASH_REDIS_REST_URL` estiver configurado.

### Consequências
- ✅ Compatível com deployments serverless
- ⚠️ Upstash REST tem latência maior que Redis TCP direto

---

## Pendências Técnicas (Tech Debt)

| ID | Problema | Prioridade |
|---|---|---|
| TD-001 | `@app.on_event` depreciado — migrar para `lifespan` | Alta |
| TD-002 | `JWT_SECRET_KEY` default inseguro (`"your-secret-key-here"`) — deve falhar em produção se não configurado | Alta |
| TD-003 | Cache in-memory em `waha_service.py` (`_chats_cache` dict global) não é thread-safe com async | Média |
| TD-004 | `deque` de `webhook_events_cache` é estado global no módulo do controller | Baixa |
| TD-005 | Cobertura de testes em 32% — meta: 80% | Média |
| TD-006 | DTOs de request/response sem Pydantic models explícitos (usando `Dict[str, Any]`) | Média |
| TD-007 | `verify_ssl` controlado por env `SSL_VERIFY` mas sem validação em startup | Baixa |
