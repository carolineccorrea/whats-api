# Layer Patterns & Code Templates

Ready-to-use templates for each clean architecture layer in this project.

---

## 1. Domain Interface

**File:** `src/domain/interfaces/i_<name>_service.py`

```python
"""
Interface: <Name> Service
Responsibility: Define the contract for <describe purpose>
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from src.domain.entities.<entity> import <EntityType>


class I<Name>Service(ABC):
    """Interface for <name> operations."""

    @abstractmethod
    async def <verb>_<noun>(self, param: str) -> Dict[str, Any]:
        """<What this method does>."""
        pass
```

Rules:
- Class name must start with `I`, extend `ABC`.
- Every method is `@abstractmethod` with a docstring.
- Only import from `src.domain.*` — never `httpx`, `motor`, `redis`, etc.

---

## 2. Domain Entity

**File:** `src/domain/entities/<name>.py`

```python
"""Entity: <Name>"""

from typing import Optional
from pydantic import BaseModel, Field


class <Name>(BaseModel):
    id: Optional[str] = None
    <field>: str

    class Config:
        from_attributes = True


class <Name>Create(BaseModel):
    <field>: str


class <Name>Update(BaseModel):
    <field>: Optional[str] = None
```

Rules:
- Use Pydantic `BaseModel`.
- No infrastructure imports (no DB models, no HTTP types).

---

## 3. Domain Error

**File:** `src/domain/errors.py` (extend existing file)

```python
class <Name>NotFoundError(Exception):
    """Raised when a <name> cannot be found."""
    def __init__(self, identifier: str):
        super().__init__(f"<Name> '{identifier}' not found.")
        self.identifier = identifier


class <Name>ValidationError(Exception):
    """Raised when <name> data fails domain validation."""
    pass
```

---

## 4. Use Case

**File:** `src/application/use_cases/<verb>_<noun>.py`

```python
from typing import Any, Dict

from src.domain.interfaces.i_<service> import I<Name>Service
from src.domain.interfaces.i_<repo> import I<Name>Repository  # if needed


class <Verb><Noun>UseCase:
    def __init__(
        self,
        <service>: I<Name>Service,
        <repo>: I<Name>Repository,  # inject all deps as interfaces
    ):
        self.<service> = <service>
        self.<repo> = <repo>

    async def execute(self, param: str) -> Dict[str, Any]:
        """Orchestrate business logic — no HTTP, no DB details."""
        result = await self.<service>.<method>(param)
        return result
```

Rules:
- Constructor receives **only interfaces** (never concrete classes).
- No `import httpx`, `import motor`, `import redis`.
- Contains logic to coordinate between interfaces — not raw HTTP calls.

---

## 5. Concrete Adapter (Infrastructure)

**File:** `src/infrastructure/adapters/waha_<name>_service.py`

```python
from typing import Any, Dict

from src.domain.interfaces.i_<name>_service import I<Name>Service
from src.infrastructure.adapters.waha_client import WAHAClient
from src.logger import get_logger

logger = get_logger("<name>_service")


class Waha<Name>Service(I<Name>Service):
    """Implements I<Name>Service using the WAHA API."""

    def __init__(self, client: WAHAClient):
        self._client = client

    async def <verb>_<noun>(self, param: str) -> Dict[str, Any]:
        """Delegate to WAHA client."""
        return await self._client.request(
            "GET", f"/api/<endpoint>/{param}"
        )
```

Rules:
- Explicitly extend the interface: `class Waha<Name>Service(I<Name>Service)`.
- Implement every `@abstractmethod` — a `TypeError` at runtime means one is missing.
- OK to import `httpx`, `motor`, `redis`, `src.config` here.

---

## 6. DI Container Registration

**File:** `src/infrastructure/services/dependency_container.py`

```python
from functools import lru_cache

from src.application.use_cases.<verb>_<noun> import <Verb><Noun>UseCase
from src.infrastructure.adapters.waha_client import WAHAClient
from src.infrastructure.adapters.waha_<name>_service import Waha<Name>Service


@lru_cache()
def get_<verb>_<noun>_use_case() -> <Verb><Noun>UseCase:
    client = WAHAClient()
    service = Waha<Name>Service(client)
    return <Verb><Noun>UseCase(service)
```

Use `@lru_cache()` for singletons. Use a plain function (no cache) when the use case holds request-scoped state.

---

## 7. FastAPI Controller

**File:** `src/presentation/controllers/<name>_controller.py`

```python
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from src.application.use_cases.<verb>_<noun> import <Verb><Noun>UseCase
from src.infrastructure.services.dependency_container import get_<verb>_<noun>_use_case

router = APIRouter(prefix="/api", tags=["<Name>"])


class <Name>Request(BaseModel):
    param: str


@router.post("/<endpoint>", status_code=status.HTTP_200_OK)
async def <endpoint_handler>(
    body: <Name>Request,
    use_case: <Verb><Noun>UseCase = Depends(get_<verb>_<noun>_use_case),
):
    """<One-line description>."""
    try:
        result = await use_case.execute(body.param)
        return result
    except SomeDomainError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
```

Then in `src/main.py`:
```python
from src.presentation.controllers import <name>_controller
app.include_router(<name>_controller.router)
```

Rules:
- Only HTTP parsing (`Request`, `Response`, `HTTPException`) lives here.
- Never call WAHA client, Redis, MongoDB directly in a controller.
- Catch **domain errors** and convert to HTTP status codes.

---

## 8. Repository Pattern

**File:** `src/infrastructure/repositories/<name>_repository.py`

```python
from typing import List, Optional

from src.domain.entities.<entity> import <Entity>, <EntityCreate>
from src.domain.interfaces.i_<entity>_repository import I<Entity>Repository
from src.infrastructure.database.mongodb import get_db


class <Entity>Repository(I<Entity>Repository):

    def __init__(self):
        self._collection_name = "<collection>"

    async def _get_collection(self):
        db = await get_db()
        return db[self._collection_name]

    async def get_by_id(self, entity_id: str) -> Optional[<Entity>]:
        col = await self._get_collection()
        doc = await col.find_one({"_id": entity_id})
        return <Entity>(**doc) if doc else None

    async def create(self, data: <EntityCreate>) -> <Entity>:
        col = await self._get_collection()
        result = await col.insert_one(data.model_dump())
        return await self.get_by_id(str(result.inserted_id))
```
