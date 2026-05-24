# Violation Detection & Fixes

Common modular design violations in this codebase — how to detect them and how to fix them.

---

## Quick Detection Commands

```bash
# V1: domain imports outer layers
grep -rn "from src.infrastructure\|from src.application\|from src.presentation" src/domain/

# V2: application imports infrastructure/presentation
grep -rn "from src.infrastructure\|from src.presentation" src/application/

# V3: concrete framework libs leaking into domain or application
grep -rn "import httpx\|import motor\|import redis\|import pymongo" src/domain/ src/application/

# V4: controllers with direct infrastructure access
grep -rn "from src.infrastructure" src/presentation/controllers/

# V5: business logic in controllers (heuristic — look for >5 await calls)
grep -c "await" src/presentation/controllers/*.py
```

---

## Violation Catalogue

### V1 — Domain Imports Outer Layer

**Symptom:** `src/domain/interfaces/foo.py` does `from src.infrastructure.adapters import ...`

**Why it's wrong:** Domain must be the innermost layer with no project dependencies. Importing infrastructure couples the contract to the implementation — the interface loses its value.

**Fix:** The interface should reference only types from `src.domain.*`:

```python
# WRONG
from src.infrastructure.adapters.waha_client import WAHAClient

class IFooService(ABC):
    def __init__(self, client: WAHAClient): ...  # concrete leaking in

# CORRECT
from abc import ABC, abstractmethod

class IFooService(ABC):
    @abstractmethod
    async def do_thing(self, param: str) -> Dict[str, Any]:
        pass
```

---

### V2 — Use Case Imports Concrete Class

**Symptom:** `src/application/use_cases/send_foo.py` does `from src.infrastructure.adapters.waha_client import WAHAClient`

**Why it's wrong:** The use case is now coupled to a specific HTTP client. You can't test it without spinning up WAHA.

**Fix:** Accept the interface in `__init__`, inject the concrete from the DI container:

```python
# WRONG
from src.infrastructure.adapters.waha_client import WAHAClient

class SendFooUseCase:
    def __init__(self):
        self.client = WAHAClient()  # concrete wired inside

# CORRECT
from src.domain.interfaces.i_foo_service import IFooService

class SendFooUseCase:
    def __init__(self, foo_service: IFooService):
        self.foo_service = foo_service
```

---

### V3 — Framework Libs in Domain/Application

**Symptom:** `import httpx` or `import motor` appears in `src/domain/` or `src/application/`

**Why it's wrong:** Business rules become dependent on third-party libraries. Swapping `httpx` for `aiohttp` requires touching business logic.

**Fix:** Move the `httpx` call into `src/infrastructure/adapters/`, implement `IHttpClient`, and inject it.

```python
# WRONG — in src/application/use_cases/get_chats.py
import httpx
response = await httpx.AsyncClient().get(url)

# CORRECT — use case delegates to interface
result = await self.whatsapp_service.get_chats(session)
```

---

### V4 — Controller Bypasses Use Case

**Symptom:** A controller directly calls `WAHAClient`, `redis`, `mongodb` or instantiates a service inline.

**Why it's wrong:** HTTP layer now contains business logic — it can't be tested without a running HTTP server, and the logic is duplicated if another controller needs the same operation.

**Fix:** Extract to a use case and inject via DI:

```python
# WRONG — in a controller
@router.get("/chats")
async def get_chats():
    client = WAHAClient()              # infrastructure directly in controller
    return await client.request("GET", "/api/chats")

# CORRECT
@router.get("/chats")
async def get_chats(
    use_case: GetChatsUseCase = Depends(get_chats_use_case),
):
    return await use_case.execute(session="default")
```

---

### V5 — Fat Controller (Business Logic in HTTP Layer)

**Symptom:** A controller route handler has conditionals, loops, data transformations, or >3 `await` calls.

**Why it's wrong:** Logic can't be tested without HTTP context; it becomes duplicated when reused.

**Fix:** Move the logic to a use case method, keep the controller to parsing + one `await use_case.execute(...)`.

---

### V6 — God Interface

**Symptom:** One interface has 15+ methods covering unrelated concerns (e.g., `IWahaService` handles sessions, messages, chats, contacts, groups).

**Why it's wrong:** Violates Interface Segregation Principle — consumers are forced to depend on methods they don't use.

**Fix:** Split by role:
- `IMessageService` — sending/receiving messages
- `ISessionService` — session lifecycle
- `IWhatsAppService` — chats/contacts

This project already follows this pattern — preserve it.

---

### V7 — Skipping the Interface (Direct Concrete in DI)

**Symptom:** A use case type hint is `WahaMessageService` instead of `IMessageService`.

**Why it's wrong:** You can't swap implementations or mock in tests without changing the use case.

**Fix:**

```python
# WRONG
class SendMessageUseCase:
    def __init__(self, service: WahaMessageService): ...

# CORRECT
class SendMessageUseCase:
    def __init__(self, service: IMessageService): ...
```

---

### V8 — Settings/Config Imported in Domain

**Symptom:** `from src.config import settings` in `src/domain/`

**Why it's wrong:** Domain logic becomes environment-dependent.

**Fix:** Pass config values as constructor arguments or method parameters from the infrastructure/application layer.

---

## Testing Violations Without Running the App

```bash
# Check that domain has zero project imports (except itself)
python3 -c "
import ast, pathlib, sys
violations = []
for f in pathlib.Path('src/domain').rglob('*.py'):
    tree = ast.parse(f.read_text())
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mod = getattr(node, 'module', '') or ''
            if any(mod.startswith(p) for p in ['src.infrastructure', 'src.application', 'src.presentation']):
                violations.append(f'{f}: {mod}')
if violations:
    print('VIOLATIONS:', *violations, sep='\n')
    sys.exit(1)
else:
    print('domain layer: clean')
"
```
