# AGENTS.md

## Setup commands
- Install deps: `pip install -r requirements.txt`
- Start dev server: `python -m uvicorn src.main:app --reload`
- Run tests: `pytest tests/ -v`
- Run with Docker: `docker-compose up`

## Code style
- Python 3.9+ with type hints
- Black formatting, isort imports
- FastAPI framework with async/await
- Clean Architecture pattern (domain/use cases/infrastructure)
- Comprehensive logging with structured format

## Testing instructions
- Run full test suite: `pytest tests/ -v --cov=src`
- Run specific test: `pytest tests/test_endpoints.py -v`
- Test with coverage: `pytest --cov=src --cov-report=html`
- Integration tests require Redis and WAHA running

## Architecture overview
- **Domain Layer**: Core business logic and entities
- **Application Layer**: Use cases and business rules
- **Infrastructure Layer**: External services and adapters
- **Presentation Layer**: FastAPI controllers and middleware

## Key technologies
- **FastAPI**: Async web framework
- **Redis**: Caching and message history
- **WAHA**: WhatsApp API integration
- **PostgreSQL**: Data persistence (planned)
- **Docker**: Containerization

## Development workflow
- Create feature branch from main
- Write tests first (TDD approach)
- Run full test suite before PR
- Update documentation as needed
- Use conventional commits

## Security considerations
- JWT authentication for API endpoints
- Input validation with Pydantic models
- Rate limiting and request logging
- Environment-based configuration
- No secrets in code (use .env files)

## Deployment
- Docker Compose for local development
- Terraform for infrastructure (AWS)
- CI/CD with GitHub Actions
- Health checks and monitoring

## Common issues
- WAHA session needs to be active for WhatsApp integration
- Redis connection required for caching
- Check logs in `logs/` directory for debugging
- Use `verify_websocket_redis.py` for connectivity testing