import sys
import types
import pytest
from src.main import app
from src.domain.entities.user import User

# Fixture global para sobrescrever autenticação em todos os testes
@pytest.fixture(autouse=True, scope="function")
def override_auth_dependency():
    from bson import ObjectId
    def always_allow():
        return User(
            id=str(ObjectId()),
            name="Test User",
            email="test@test.com",
            password="123456",
            is_active=True
        )
    app.dependency_overrides = {}
    # Sobrescreve todas as dependências de autenticação
    from src.middleware import auth_middleware
    app.dependency_overrides[auth_middleware.get_current_active_user] = always_allow
    yield
    app.dependency_overrides = {}
"""
Configurações e fixtures para testes
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from motor.motor_asyncio import AsyncIOMotorDatabase


@pytest.fixture(scope="function")
def mock_database():
    """Mock do banco de dados MongoDB"""
    mock_db = MagicMock(spec=AsyncIOMotorDatabase)
    return mock_db


@pytest.fixture(scope="function")
def mock_mongodb_connection():
    """Mock da conexão MongoDB para testes de endpoints"""
    with patch("src.infrastructure.database.mongodb.MongoDB") as mock_mongodb:
        # Mock da instância do MongoDB
        mock_instance = MagicMock()
        mock_instance.is_connected = True
        mock_instance.database = MagicMock(spec=AsyncIOMotorDatabase)
        
        # Mock do método get_database para retornar um database mockado
        mock_instance.get_database.return_value = mock_instance.database
        
        # Fazer o MongoDB.get_instance() retornar nossa instância mockada
        mock_mongodb.return_value = mock_instance
        mock_mongodb.get_instance = MagicMock(return_value=mock_instance)
        
        yield mock_instance


@pytest.fixture(scope="function")
def test_client(mock_mongodb_connection):
    """Cliente de teste com banco de dados mockado"""
    # Patch da função get_database para não tentar conectar ao MongoDB real
    with patch("src.infrastructure.database.mongodb.get_database") as mock_get_db:
        mock_get_db.return_value = mock_mongodb_connection.database
        
        from src.main import app
        with TestClient(app) as client:
            yield client


@pytest.fixture(scope="function")
def mock_user_repository():
    """Mock do repositório de usuários"""
    with patch("src.infrastructure.repositories.user_repository.UserRepository") as mock_repo:
        mock_instance = AsyncMock()
        mock_repo.return_value = mock_instance
        yield mock_instance


@pytest.fixture(scope="function")
def mock_auth_service():
    """Mock do serviço de autenticação"""
    with patch("src.infrastructure.services.auth_service.AuthService") as mock_service:
        mock_instance = AsyncMock()
        mock_service.return_value = mock_instance
        yield mock_instance
