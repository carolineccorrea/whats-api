# Guia de Desenvolvimento

## Configuração do Ambiente

### Pré-requisitos
- Python 3.11+
- Docker e Docker Compose
- Git

### Setup Inicial

1. Clone o repositório:
```bash
git clone <repository-url>
cd wpp-api
```

2. Configure variáveis de ambiente:
```bash
cp .env.example .env
# Edite .env com suas credenciais
```

3. Inicie os serviços:
```bash
docker-compose up -d
```

## Estrutura do Projeto

```
wpp-api/
├── src/
│   ├── domain/          # Lógica de negócio
│   ├── application/     # Casos de uso
│   ├── infrastructure/  # Implementações
│   ├── presentation/    # API controllers
│   └── middleware/      # Middlewares
├── tests/               # Testes automatizados
├── docs/                # Documentação
├── docker/              # Dockerfiles
└── terraform/           # Infraestrutura como código
```

## Padrões de Código

### Type Hints
```python
from typing import Optional, List

async def get_chats(
    session_id: str,
    limit: int = 10
) -> List[Chat]:
    """Busca chats da sessão."""
    pass
```

### Async/Await
```python
async def fetch_data(client: HTTPClient) -> dict:
    """Use async para operações I/O."""
    response = await client.get("/endpoint")
    return response.json()
```

### Error Handling
```python
from src.domain.errors import SessionNotFoundError

async def get_session(session_id: str) -> Session:
    session = await session_repo.get(session_id)
    if not session:
        raise SessionNotFoundError(
            message=f"Session {session_id} not found",
            session_id=session_id
        )
    return session
```

### Dependency Injection
```python
from fastapi import Depends
from src.infrastructure.services.dependency_container import get_container

@router.get("/chats")
async def get_chats(
    container = Depends(get_container)
):
    service = container.whatsapp_service
    return await service.get_chats()
```

## Executando Testes

```bash
# Todos os testes
pytest

# Com cobertura
pytest --cov=src --cov-report=html

# Testes específicos
pytest tests/test_endpoints.py

# Modo verbose
pytest -v
```

## Lint e Formatação

```bash
# Verificar estilo
flake8 src/

# Formatar código
black src/

# Type checking
mypy src/
```

## Debugging

### Logs
O sistema usa logging estruturado:

```python
from src.logger import logger

logger.info("Processing request", extra={"session_id": session_id})
logger.error("Failed to fetch", exc_info=True)
```

### Docker Logs
```bash
# Ver logs de um serviço
docker-compose logs -f api

# Ver logs do WAHA
docker-compose logs -f waha
```

## Boas Práticas

1. **Commits**: Mensagens claras e objetivas
2. **Branches**: Use feature branches
3. **Code Review**: Todo código deve ser revisado
4. **Testes**: Escreva testes para novos recursos
5. **Documentação**: Mantenha docstrings atualizadas
6. **Type Hints**: Use sempre que possível
7. **Async**: Use async/await para I/O
8. **Errors**: Crie exceções específicas no domain/errors.py

## Troubleshooting

### Serviços não iniciam
```bash
docker-compose down -v
docker-compose up -d --build
```

### Problemas com cache
```bash
# Limpar cache Redis
docker-compose exec redis redis-cli FLUSHALL
```

### Erros de importação
```bash
# Reinstalar dependências
pip install -r requirements.txt --force-reinstall
```
