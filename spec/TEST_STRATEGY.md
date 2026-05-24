# WPP API — Test Strategy Specification

> **Versão**: 2.2.0  
> **Última revisão**: 2026-05-23  

---

## 1. Objetivo

Garantir que o sistema se comporta conforme as especificações em `SYSTEM_SPEC.md` e `API_SPEC.md`, com especial atenção a:
- Normalização de `chatId`
- Processamento de webhook (retorno imediato + background)
- Resiliência do cache (fallback)
- Validações de domínio

---

## 2. Pirâmide de Testes

```
         ▲
        /E2E\          testes de integração Docker (manual/CI)
       /──────\
      /  Integ  \      testes de integração com TestClient
     /────────────\
    /    Unit       \  testes de unidade de domínio e use cases
   /──────────────────\
```

| Camada | Localização | Ferramentas | Cobertura Meta |
|---|---|---|---|
| Unit | `tests/unit/` | pytest, mocks | 90% das classes de domínio |
| Integration | `tests/` | pytest + FastAPI TestClient | 70% dos endpoints |
| E2E | manual / CI | Docker Compose + curl | Fluxos principais |

---

## 3. Cobertura Atual vs. Meta

| Módulo | Cobertura Atual | Meta |
|---|---|---|
| `src/domain/` | ~60% | 90% |
| `src/application/use_cases/` | ~40% | 80% |
| `src/infrastructure/adapters/` | ~20% | 60% |
| `src/presentation/controllers/` | ~30% | 70% |
| `src/middleware/` | ~50% | 80% |
| **Total** | **~32%** | **80%** |

---

## 4. Testes Existentes

### `tests/unit/`
| Arquivo | O que testa |
|---|---|
| `test_waha_chat_id.py` | Normalização de chatId |
| `test_domain_errors.py` | Hierarquia de erros |
| `test_error_handler_middleware.py` | Middleware de erro |
| `test_send_message_use_case.py` | Use case de envio |
| `test_waha_auto_starter.py` | Auto-inicialização de sessão |

### `tests/` (integração)
| Arquivo | O que testa |
|---|---|
| `test_endpoints.py` | Endpoints principais via TestClient |
| `test_websocket.py` | Conexão e broadcast WebSocket |
| `test_redis_cache.py` | Cache Redis |
| `test_contact_deduplication.py` | Deduplicação de contatos |
| `test_validation.py` | Validadores de domínio |
| `test_server_config.py` | Configuração do servidor |

---

## 5. Cenários de Teste Prioritários

### 5.1 Normalização de chatId (RF-02)
```
TC-01: "5521999" → "5521999@c.us"
TC-02: "5521999@c.us" → "5521999@c.us" (idempotente)
TC-03: "5521999@g.us" → "5521999@g.us" (preserva grupo)
TC-04: "5521999@s.whatsapp.net" → "5521999@c.us"
TC-05: "" → ValidationError
TC-06: "abc" → ValidationError
```

### 5.2 Webhook (RF-03)
```
TC-10: POST /webhook com evento "message" válido → 200 imediato
TC-11: POST /webhook com fromMe=true → não armazenado no cache de debug
TC-12: POST /webhook com JSON inválido → 400
TC-13: POST /webhook com body vazio → 400
TC-14: POST /webhook com evento "session.status" → broadcast WebSocket
TC-15: POST /webhook com evento desconhecido → 200 (ignorado com log)
```

### 5.3 Validação de Mensagens (RF-02)
```
TC-20: text > 4096 chars → ValidationError 400
TC-21: text vazio → ValidationError 400
TC-22: buttons > 3 itens → ValidationError 400
TC-23: chatId vazio → ValidationError 400
TC-24: chatId inválido ("abc@x.us") → ValidationError 400
```

### 5.4 Cache (RF-04)
```
TC-30: Cache hit retorna dados sem chamar WAHA
TC-31: Cache miss chama WAHA e armazena resultado
TC-32: Redis indisponível → fallback para MemoryCache
TC-33: GET /cache/health → 200 com status
TC-34: Expiração de TTL → próxima req vai ao WAHA
```

### 5.5 Autenticação (RF-07)
```
TC-40: Login com credenciais válidas → JWT token
TC-41: Login com senha errada → 401
TC-42: Rota protegida sem token → 401
TC-43: Rota protegida com token expirado → 401
TC-44: Rota com X-API-Key válida → 200
TC-45: /webhook sem auth → 200 (rota pública)
```

### 5.6 Resiliência (RNF-02)
```
TC-50: WAHA indisponível → retentativas com backoff, depois 502
TC-51: MongoDB offline → webhooks ainda processados (Redis/cache)
TC-52: Redis offline → sistema usa MemoryCache
```

---

## 6. Estratégia de Mock

### Mocks de Infraestrutura
```python
# Exemplo: mock de WAHAService nos controllers
app.dependency_overrides[get_whatsapp_service] = lambda: MockWAHAService()
```

### Fixtures Padrão (conftest.py)
```python
@pytest.fixture
def client() -> TestClient:
    return TestClient(app)

@pytest.fixture
def webhook_event() -> dict:
    return {
        "event": "message",
        "session": "default",
        "payload": {"from": "5521999@c.us", "body": "Teste", "fromMe": False}
    }

@pytest.fixture
def mock_waha_service() -> MagicMock:
    service = MagicMock(spec=IWhatsAppService)
    service.get_chats = AsyncMock(return_value=[])
    return service
```

---

## 7. Execução

```bash
# Todos os testes
pytest tests/ -v

# Apenas unitários
pytest tests/unit/ -v

# Com cobertura
pytest tests/ --cov=src --cov-report=term-missing

# Falhar se cobertura < 32% (baseline)
pytest tests/ --cov=src --cov-fail-under=32

# Teste específico
pytest tests/unit/test_waha_chat_id.py -v
```

---

## 8. CI/CD

O pipeline de CI deve:
1. Executar `ruff check src/` — zero erros
2. Executar `black --check src/` — zero diffs
3. Executar `pytest tests/ --cov=src --cov-fail-under=32`
4. Falhar o build se qualquer etapa falhar

Meta futura: aumentar `--cov-fail-under` para 80% conforme novos testes são adicionados.
