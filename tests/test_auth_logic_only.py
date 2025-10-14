"""
Testes unitários que funcionam sem MongoDB
Testam apenas a lógica de negócio do sistema de autenticação
"""

import pytest
from unittest.mock import Mock, AsyncMock
from src.infrastructure.services.auth_service import AuthService
from src.domain.entities.user import User, UserCreate
from bcrypt import hashpw, gensalt, checkpw


class TestAuthServiceLogic:
    """Testa lógica do AuthService sem dependências externas"""
    
    def setup_method(self):
        """Setup para cada teste"""
        # Mock do repository
        self.mock_repo = AsyncMock()
        self.auth_service = AuthService(user_repository=self.mock_repo)
    
    def test_hash_password(self):
        """Testa hash de senha"""
        password = "senha123"
        hashed = self.auth_service.hash_password(password)
        
        assert hashed != password
        assert checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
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
        """Testa registro de usuário com sucesso"""
        # Mock: email não existe
        self.mock_repo.user_exists.return_value = False
        
        # Mock: usuário criado
        user_data = UserCreate(
            name="João Silva", 
            email="joao@test.com", 
            password="senha123"
        )
        
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com", 
            password="hashed_password",
            is_active=True
        )
        
        self.mock_repo.create_user.return_value = mock_user
        
        result = await self.auth_service.register_user(user_data)
        
        assert result == mock_user
        self.mock_repo.user_exists.assert_called_once_with("joao@test.com")
        self.mock_repo.create_user.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_register_user_email_exists(self):
        """Testa registro com email já existente"""
        # Mock: email já existe
        self.mock_repo.user_exists.return_value = True
        
        user_data = UserCreate(
            name="João Silva", 
            email="joao@test.com", 
            password="senha123"
        )
        
        with pytest.raises(ValueError, match="Email já está em uso"):
            await self.auth_service.register_user(user_data)
        
        self.mock_repo.user_exists.assert_called_once_with("joao@test.com")
        self.mock_repo.create_user.assert_not_called()
    
    @pytest.mark.asyncio 
    async def test_authenticate_user_success(self):
        """Testa autenticação de usuário com sucesso"""
        # Mock: usuário encontrado
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=True
        )
        
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        from src.domain.entities.user import UserLogin
        login_data = UserLogin(email="joao@test.com", password="senha123")
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result == mock_user
        self.mock_repo.get_user_by_email.assert_called_once_with("joao@test.com")
    
    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(self):
        """Testa autenticação com usuário não encontrado"""
        # Mock: usuário não encontrado
        self.mock_repo.get_user_by_email.return_value = None
        
        from src.domain.entities.user import UserLogin
        login_data = UserLogin(email="joao@test.com", password="senha123")
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None
        self.mock_repo.get_user_by_email.assert_called_once_with("joao@test.com")
    
    @pytest.mark.asyncio
    async def test_authenticate_user_wrong_password(self):
        """Testa autenticação com senha incorreta"""
        # Mock: usuário encontrado
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=True
        )
        
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        from src.domain.entities.user import UserLogin
        login_data = UserLogin(email="joao@test.com", password="senha_errada")
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None
        self.mock_repo.get_user_by_email.assert_called_once_with("joao@test.com")
    
    @pytest.mark.asyncio
    async def test_authenticate_user_inactive(self):
        """Testa autenticação com usuário inativo"""
        # Mock: usuário inativo
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password=self.auth_service.hash_password("senha123"),
            is_active=False  # Usuário inativo
        )
        
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        from src.domain.entities.user import UserLogin
        login_data = UserLogin(email="joao@test.com", password="senha123")
        result = await self.auth_service.authenticate_user(login_data)
        
        assert result is None
        self.mock_repo.get_user_by_email.assert_called_once_with("joao@test.com")


class TestTokenGeneration:
    """Testa geração de tokens JWT"""
    
    def setup_method(self):
        """Setup para cada teste"""
        self.mock_repo = AsyncMock()
        self.auth_service = AuthService(user_repository=self.mock_repo)
    
    @pytest.mark.asyncio
    async def test_create_access_token(self):
        """Testa criação de token de acesso"""
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password="hashed_password",
            is_active=True
        )
        
        token = await self.auth_service.create_access_token(mock_user)
        
        assert token.access_token is not None
        assert token.token_type == "bearer"
        assert len(token.access_token) > 0
    
    @pytest.mark.asyncio
    async def test_verify_token_valid(self):
        """Testa verificação de token válido"""
        mock_user = User(
            id="507f1f77bcf86cd799439011",
            name="João Silva",
            email="joao@test.com",
            password="hashed_password",
            is_active=True
        )
        
        # Mock: usuário encontrado durante verificação
        self.mock_repo.get_user_by_email.return_value = mock_user
        
        token = await self.auth_service.create_access_token(mock_user)
        
        verified_user = await self.auth_service.verify_token(token.access_token)
        
        assert verified_user is not None
        assert verified_user.email == "joao@test.com"
    
    @pytest.mark.asyncio
    async def test_verify_token_invalid(self):
        """Testa verificação de token inválido"""
        invalid_token = "token_invalido"
        
        verified_user = await self.auth_service.verify_token(invalid_token)
        
        assert verified_user is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])