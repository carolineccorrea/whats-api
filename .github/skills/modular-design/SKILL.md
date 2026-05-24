---
name: modular-design
description: 'Enforce and apply modular design / clean architecture principles for this FastAPI + WhatsApp project. Use when: adding a new feature, use case, adapter, entity, controller, interface, or service; reviewing code for layer violations; checking the dependency rule; wiring DI container; debugging import cycles; asking "where does this code go?". Provides templates, layer responsibilities, dependency rules, and violation detection for the src/ clean-architecture layout.'
argument-hint: 'Describe the feature, component, or violation to review (e.g. "add notification use case", "review waha_client for violations")'
---

# Modular Design Skill

## Architecture Overview

This project uses **Clean Architecture** across four strict layers:

```
┌──────────────────────────────────────┐
│  presentation/  (FastAPI routers)    │  ← outermost
├──────────────────────────────────────┤
│  infrastructure/ (adapters, cache,   │
│  db, services, repositories,         │
│  websocket)                          │
├──────────────────────────────────────┤
│  application/   (use cases, DTOs)    │
├──────────────────────────────────────┤
│  domain/        (entities,           │
│  interfaces, models, errors,         │  ← innermost / no deps
│  validators, utils)                  │
└──────────────────────────────────────┘
```

**The Dependency Rule** (never violate):
- `domain` → imports nothing from this project
- `application` → imports only from `domain`
- `infrastructure` → imports from `domain` and `application`
- `presentation` → imports from `domain`, `application`, and `infrastructure`
- `middleware` → imports from `domain` and `infrastructure`

---

## When to Use This Skill

| Trigger | Action |
|---|---|
| "add a new feature / endpoint" | Follow [New Feature Procedure](#new-feature-procedure) |
| "where does X code go?" | Consult [Layer Responsibilities](#layer-responsibilities) |
| "review this file for violations" | Run [Violation Checklist](./references/violation-guide.md) |
| "create an interface / use case / adapter" | Use [Layer Patterns & Templates](./references/patterns.md) |
| "wire dependency injection" | See [DI Container section](#di-container-wiring) |
| "check coupling / import cycles" | See [Coupling Detection](#coupling-detection) |

---

## Layer Responsibilities

### `src/domain/` — Pure Business Rules
- **`entities/`** — Pydantic models for core concepts (`Chat`, `User`, `Token`). No HTTP, no DB.
- **`interfaces/`** — ABCs (`IWhatsAppService`, `ICacheRepository`…). Only types and contracts.
- **`models.py`** — Shared value objects and Pydantic schemas used across layers.
- **`errors.py`** — Domain-specific exception classes.
- **`validators.py`** — Pure validation logic (no side effects).
- **`utils/`** — Stateless helper functions (e.g., `waha_chat_id.py`).

### `src/application/` — Use Cases
- **`use_cases/`** — One class per use case. Receives interfaces via `__init__`, orchestrates business logic, returns domain types. **No `import httpx`, `import motor`, `import redis`**.
- **`dtos/`** — Data-transfer objects for use-case inputs/outputs when domain entities are insufficient.

### `src/infrastructure/` — Implementations
- **`adapters/`** — Concrete implementations of domain interfaces for WAHA (e.g., `WahaMessageService` implements `IMessageService`).
- **`cache/`** — Redis, memory, hybrid cache implementations of `ICacheRepository` / `ICacheService`.
- **`database/`** — MongoDB connection setup.
- **`repositories/`** — Concrete repositories implementing `IUserRepository`, `IMessageCacheRepository`.
- **`services/`** — Concrete service implementations (`AuthService`) + DI container.
- **`websocket/`** — Concrete `IWebSocketManager`.

### `src/presentation/` — HTTP Interface
- **`controllers/`** — FastAPI `APIRouter` instances. Only HTTP parsing, delegation to use cases. **No business logic**.

### `src/middleware/` — Cross-cutting Concerns
- Auth, error handling, request logging. No business logic.

---

## New Feature Procedure

Use [patterns reference](./references/patterns.md) for code templates at each step.

### Step 1 — Define the Contract (domain)
Create or extend an interface in `src/domain/interfaces/`:
```
src/domain/interfaces/i_<name>.py   # e.g., i_notification_service.py
```
- Extend `ABC`, prefix class with `I`, methods are `@abstractmethod`.
- Import only from `src.domain.*`.

### Step 2 — Add Domain Types (if needed)
- New entity → `src/domain/entities/<name>.py`
- New error → add to `src/domain/errors.py`
- New shared schema → add to `src/domain/models.py`

### Step 3 — Write the Use Case (application)
Create `src/application/use_cases/<verb>_<noun>.py`:
- Receive dependencies as interfaces in `__init__`.
- Single `execute()` method (or named methods for simple cases).
- Only imports from `src.domain.*`.

### Step 4 — Implement the Adapter (infrastructure)
Create `src/infrastructure/adapters/<provider>_<name>.py`:
- `class WahaNotificationService(INotificationService):`
- Implements every `@abstractmethod` from the interface.
- Can import `httpx`, `motor`, `redis`, `src.config`, etc.

### Step 5 — Register in DI Container
Open `src/infrastructure/services/dependency_container.py`:
- Instantiate the concrete adapter.
- Inject into the use case.
- Expose a `get_<use_case>()` dependency function.

### Step 6 — Expose via Controller (presentation)
Create or extend `src/presentation/controllers/<name>_controller.py`:
- `router = APIRouter(prefix="/api", tags=[...])`
- Inject use case via `Depends(get_<use_case>)`.
- No business logic in route handler — only parsing + delegation.
- Register router in `src/main.py`.

### Step 7 — Test
- Unit test use case with mocked interfaces (`tests/unit/test_<name>.py`).
- Integration test the endpoint in `tests/test_endpoints.py`.

---

## DI Container Wiring

`src/infrastructure/services/dependency_container.py` is the only place where concrete implementations are instantiated and composed:

```python
# Pattern: factory function returning use case with injected dependencies
def get_send_message_use_case() -> SendMessageUseCase:
    message_service: IMessageService = WahaMessageService(WAHAClient())
    return SendMessageUseCase(message_service)
```

Rules:
- Use cases never `import` concrete classes directly.
- Controllers receive only use cases through `Depends()`.
- Container may import from all layers — it is the composition root.

---

## Coupling Detection

Run this to find cross-layer import violations:

```bash
# Find domain importing from infrastructure/application
grep -r "from src.infrastructure\|from src.application\|from src.presentation" src/domain/

# Find application importing from infrastructure/presentation
grep -r "from src.infrastructure\|from src.presentation" src/application/

# Find domain interfaces importing concrete types
grep -r "import httpx\|import motor\|import redis" src/domain/
```

See [violation-guide](./references/violation-guide.md) for fixes.

---

## Quick Reference

| What to create | Where | Naming |
|---|---|---|
| Interface (contract) | `src/domain/interfaces/` | `I<Name>Service`, `I<Name>Repository` |
| Entity / Value Object | `src/domain/entities/` | PascalCase Pydantic model |
| Domain error | `src/domain/errors.py` | `<Name>Error(Exception)` |
| Use case | `src/application/use_cases/` | `<Verb><Noun>UseCase` |
| DTO | `src/application/dtos/` | `<Name>Input`, `<Name>Output` |
| Concrete adapter | `src/infrastructure/adapters/` | `Waha<Name>Service` |
| Cache impl | `src/infrastructure/cache/` | `<Provider>Cache` |
| Repository impl | `src/infrastructure/repositories/` | `<Name>Repository` |
| Controller | `src/presentation/controllers/` | `<name>_controller.py`, `router` var |
| Middleware | `src/middleware/` | `<name>_middleware.py` or `<name>.py` |
