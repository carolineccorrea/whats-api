"""
Testes para o sistema de autenticação e usuários
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from src.domain.entities.user import User, UserCreate, UserLogin


class TestAuthEndpoints:
    """Testes para endpoints de autenticação"""

    @patch("src.middleware.auth_middleware.get_user_repository")
    @patch("src.infrastructure.services.auth_service.AuthService.register_user")
    def test_register_user_success(self, mock_register, mock_get_repo, test_client):
        """Testa registro de usuário com sucesso"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        # Mock do usuário criado
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password="hashed_password",
            company_id="empresa_abc",
            is_active=True
        )
        mock_register.return_value = mock_user
        
        payload = {
            "name": "João Silva",
            "email": "joao@test.com",
            "password": "senha123",
            "company_id": "empresa_abc"
        }
        
        response = test_client.post("/api/auth/register", json=payload)
        
        assert response.status_code == 201
        result = response.json()
        assert result["name"] == "João Silva"
        assert result["email"] == "joao@test.com"
        assert "password" not in result  # Senha não deve aparecer na resposta

    @patch("src.middleware.auth_middleware.get_user_repository")
    @patch("src.infrastructure.services.auth_service.AuthService.register_user")
    def test_register_user_email_exists(self, mock_register, mock_get_repo, test_client):
        """Testa registro com email já existente"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        mock_register.side_effect = ValueError("Email já está em uso")
        
        payload = {
            "name": "João Silva",
            "email": "joao@test.com",
            "password": "senha123"
        }
        
        response = test_client.post("/api/auth/register", json=payload)
        
        assert response.status_code == 400
        result = response.json()
        # A mensagem pode estar em "detail" ou em "message", vamos verificar ambas
        error_message = None
        if isinstance(result.get("detail"), dict):
            error_message = result["detail"].get("message", str(result.get("detail")))
        elif "message" in result:
            error_message = result["message"]
        elif "detail" in result:
            error_message = result["detail"]
        
        assert error_message is not None
        assert "Email já está em uso" in error_message

    @patch("src.middleware.auth_middleware.get_user_repository")
    @patch("src.infrastructure.services.auth_service.AuthService.authenticate_user")
    @patch("src.infrastructure.services.auth_service.AuthService.create_access_token")
    def test_login_success(self, mock_create_token, mock_authenticate, mock_get_repo, test_client):
        """Testa login com sucesso"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        # Mock do usuário autenticado
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password="hashed_password",
            is_active=True
        )
        mock_authenticate.return_value = mock_user
        
        # Mock do token
        from src.domain.entities.user import Token
        mock_token = Token(access_token="fake_token", token_type="bearer")
        mock_create_token.return_value = mock_token
        
        payload = {
            "email": "joao@test.com",
            "password": "senha123"
        }
        
        response = test_client.post("/api/auth/login", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert result["access_token"] == "fake_token"
        assert result["token_type"] == "bearer"

    @patch("src.middleware.auth_middleware.get_user_repository")
    @patch("src.infrastructure.services.auth_service.AuthService.authenticate_user")
    def test_login_invalid_credentials(self, mock_authenticate, mock_get_repo, test_client):
        """Testa login com credenciais inválidas"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        mock_authenticate.return_value = None
        
        payload = {
            "email": "joao@test.com",
            "password": "senha_errada"
        }
        
        response = test_client.post("/api/auth/login", json=payload)
        
        assert response.status_code == 401
        result = response.json()
        assert "Email ou senha incorretos" in result["detail"]

    @patch("src.middleware.auth_middleware.get_user_repository")
    def test_register_invalid_email(self, mock_get_repo, test_client):
        """Testa registro com email inválido"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        payload = {
            "name": "João Silva",
            "email": "email_invalido",
            "password": "senha123"
        }
        
        response = test_client.post("/api/auth/register", json=payload)
        
        assert response.status_code == 422  # Validation error

    @patch("src.middleware.auth_middleware.get_user_repository")
    def test_register_weak_password(self, mock_get_repo, test_client):
        """Testa registro com senha fraca"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        payload = {
            "name": "João Silva",
            "email": "joao@test.com",
            "password": "123"  # Muito curta
        }
        
        response = test_client.post("/api/auth/register", json=payload)
        
        assert response.status_code == 422  # Validation error

    @patch("src.middleware.auth_middleware.get_user_repository")
    def test_register_missing_name(self, mock_get_repo, test_client):
        """Testa registro sem nome"""
        # Mock do repositório
        mock_repo = AsyncMock()
        mock_get_repo.return_value = mock_repo
        
        payload = {
            "email": "joao@test.com",
            "password": "senha123"
        }
        
        response = test_client.post("/api/auth/register", json=payload)
        
        assert response.status_code == 422  # Validation error


class TestAuthService:
    """Testes para o serviço de autenticação"""

    def setup_method(self):
        """Setup para cada teste"""
        from src.infrastructure.services.auth_service import AuthService
        from unittest.mock import AsyncMock
        
        # Mock do repositório
        self.mock_repo = AsyncMock()
        self.auth_service = AuthService(self.mock_repo)

    def test_hash_password(self):
        """Testa hash de senha"""
        password = "senha123"
        hashed = self.auth_service.hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 20
        assert self.auth_service.verify_password(password, hashed) is True

    def test_verify_password_correct(self):
        """Testa verificação de senha correta"""
        password = "senha123"
        hashed = self.auth_service.hash_password(password)
        
        assert self.auth_service.verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Testa verificação de senha incorreta"""
        password = "senha123"
        wrong_password = "senha_errada"
        hashed = self.auth_service.hash_password(password)
        
        assert self.auth_service.verify_password(wrong_password, hashed) is False

    @pytest.mark.asyncio
    async def test_register_user_success(self):
        """Testa registro de usuário"""
        user_data = UserCreate(
            name="João Silva",
            email="joao@test.com", 
            password="senha123"
        )
        
        # Mock: usuário não existe
        self.mock_repo.user_exists.return_value = False
        
        # Mock: criação bem-sucedida
        mock_created_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password="hashed_password",
            is_active=True
        )
        self.mock_repo.create_user.return_value = mock_created_user
        
        result = await self.auth_service.register_user(user_data)
        
        assert result.name == "João Silva"
        assert result.email == "joao@test.com"
        self.mock_repo.user_exists.assert_called_once_with("joao@test.com")
        self.mock_repo.create_user.assert_called_once()

    @pytest.mark.asyncio
    async def test_register_user_email_exists(self):
        """Testa registro com email existente"""
        user_data = UserCreate(
            name="João Silva",
            email="joao@test.com",
            password="senha123"
        )
        
        # Mock: usuário já existe
        self.mock_repo.user_exists.return_value = True
        
        with pytest.raises(ValueError, match="Email já está em uso"):
            await self.auth_service.register_user(user_data)

    @pytest.mark.asyncio
    async def test_authenticate_user_success(self):
        """Testa autenticação bem-sucedida"""
        login_data = UserLogin(email="joao@test.com", password="senha123")
        
        # Mock: usuário existe e está ativo
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=True
        )
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is not None
        assert result.email == "joao@test.com"

    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(self):
        """Testa autenticação com usuário inexistente"""
        login_data = UserLogin(email="inexistente@test.com", password="senha123")
        
        # Mock: usuário não encontrado
        self.mock_repo.get_user_by_email.return_value = None
        
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_user_wrong_password(self):
        """Testa autenticação com senha errada"""
        login_data = UserLogin(email="joao@test.com", password="senha_errada")
        
        # Mock: usuário existe mas senha está errada
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=True
        )
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_user_inactive(self):
        """Testa autenticação com usuário inativo"""
        login_data = UserLogin(email="joao@test.com", password="senha123")
        
        # Mock: usuário existe mas está inativo
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=False  # Inativo
        )
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None


class TestUserRepository:
    """Testes para o repositório de usuários"""

    def setup_method(self):
        """Setup para cada teste"""
        from unittest.mock import AsyncMock
        
        # Mock da coleção MongoDB
        self.mock_collection = AsyncMock()
        self.mock_database = MagicMock()
        self.mock_database.users = self.mock_collection
        
        from src.infrastructure.repositories.user_repository import MongoUserRepository
        self.repo = MongoUserRepository(self.mock_database)

    @pytest.mark.asyncio
    async def test_create_user_success(self):
        """Testa criação de usuário"""
        user_data = UserCreate(
            name="João Silva",
            email="joao@test.com",
            password="hashed_password"
        )
        
        # Mock: inserção bem-sucedida
        from bson import ObjectId
        mock_id = ObjectId()
        self.mock_collection.insert_one.return_value.inserted_id = mock_id
        
        # Mock: busca do usuário criado
        mock_user_doc = {
            "_id": mock_id,
            "name": "João Silva",
            "email": "joao@test.com",
            "password": "hashed_password",
            "is_active": True
        }
        self.mock_collection.find_one.return_value = mock_user_doc
        
        result = await self.repo.create_user(user_data)
        
        assert result.name == "João Silva"
        assert result.email == "joao@test.com"
        self.mock_collection.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_user_by_email_found(self):
        """Testa busca de usuário por email - encontrado"""
        email = "joao@test.com"
        
        # Mock: usuário encontrado
        from bson import ObjectId
        mock_user_doc = {
            "_id": ObjectId(),
            "name": "João Silva",
            "email": email,
            "password": "hashed_password",
            "is_active": True
        }
        self.mock_collection.find_one.return_value = mock_user_doc
        
        result = await self.repo.get_user_by_email(email)
        
        assert result is not None
        assert result.email == email
        self.mock_collection.find_one.assert_called_once_with({"email": email})

    @pytest.mark.asyncio
    async def test_get_user_by_email_not_found(self):
        """Testa busca de usuário por email - não encontrado"""
        email = "inexistente@test.com"
        
        # Mock: usuário não encontrado
        self.mock_collection.find_one.return_value = None
        
        result = await self.repo.get_user_by_email(email)
        
        assert result is None

    @pytest.mark.asyncio
    async def test_user_exists_true(self):
        """Testa verificação de existência - usuário existe"""
        email = "joao@test.com"
        
        # Mock: usuário existe
        self.mock_collection.count_documents.return_value = 1
        
        result = await self.repo.user_exists(email)
        
        assert result is True
        self.mock_collection.count_documents.assert_called_once_with({
            "email": email,
            "is_active": True
        })

    @pytest.mark.asyncio
    async def test_user_exists_false(self):
        """Testa verificação de existência - usuário não existe"""
        email = "inexistente@test.com"
        
        # Mock: usuário não existe
        self.mock_collection.count_documents.return_value = 0
        
        result = await self.repo.user_exists(email)
        
        assert result is False