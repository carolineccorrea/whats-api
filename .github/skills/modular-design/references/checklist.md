# Modular Design Review Checklist

Use this before opening a PR or after adding any new component.

---

## New Interface (`src/domain/interfaces/`)

- [ ] Class name starts with `I` and extends `ABC`
- [ ] All methods are `@abstractmethod`
- [ ] No imports from `src.infrastructure`, `src.application`, or `src.presentation`
- [ ] No imports of `httpx`, `motor`, `redis`, `pymongo`
- [ ] Types used come from `src.domain.entities.*`, `src.domain.models`, or stdlib
- [ ] Each method has a docstring

## New Use Case (`src/application/use_cases/`)

- [ ] Receives dependencies via constructor as **interface types** (not concrete)
- [ ] No `from src.infrastructure.*` imports
- [ ] No `import httpx`, `import motor`, `import redis`
- [ ] No `from src.config import settings` (pass values in if needed)
- [ ] No FastAPI types (`Request`, `Response`, `Depends`, `HTTPException`)
- [ ] Single responsibility — one main workflow per class
- [ ] Unit test exists in `tests/unit/test_<use_case>.py` using mocked interfaces

## New Adapter (`src/infrastructure/adapters/`)

- [ ] Class explicitly inherits from the corresponding domain interface
- [ ] Every `@abstractmethod` from the interface is implemented
- [ ] File is in `src/infrastructure/adapters/`, not in `domain/` or `application/`
- [ ] Uses `WAHAClient` or another infrastructure client for I/O
- [ ] Logger uses `get_logger` from `src.logger`

## New Controller (`src/presentation/controllers/`)

- [ ] Defines a `router = APIRouter(prefix="/api", tags=[...])` variable
- [ ] Router is registered in `src/main.py` via `app.include_router`
- [ ] Route handler injects use case via `Depends(get_<use_case>)`
- [ ] No direct calls to `WAHAClient`, `redis`, `motor`, or any infrastructure class
- [ ] Domain errors are caught and converted to `HTTPException`
- [ ] No business logic (no conditionals over domain state, no data transformation)

## DI Container (`src/infrastructure/services/dependency_container.py`)

- [ ] Each new use case has a corresponding `get_<name>_use_case()` factory
- [ ] Concrete classes are only instantiated in the container (not in controllers or use cases)
- [ ] Use `@lru_cache()` for stateless singletons; plain function for request-scoped instances

## General Dependency Rule

- [ ] Run violation detection (see [violation-guide](./violation-guide.md)) — zero output expected
- [ ] No circular imports (Python import error on startup is the signal)
- [ ] No `from src.domain import *` or `from src.application import *` wildcard imports

## PR Self-Review Questions

1. **Can the use case be tested without starting the server?** (Yes = correct)
2. **Can the adapter be swapped without touching domain or application code?** (Yes = correct)
3. **Does the controller do anything besides parse the request and call the use case?** (No = correct)
4. **Is there a new interface for every new external dependency?** (Yes = correct)
5. **Are all new dependencies injected, not instantiated inline?** (Yes = correct)
