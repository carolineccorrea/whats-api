"""
Interface do serviço de autenticação
"""

from abc import ABC, abstractmethod
from typing import Optional

from src.domain.entities.user import Token, User, UserCreate, UserLogin


class IAuthService(ABC):
    """Interface para serviço de autenticação"""

    @abstractmethod
    async def register_user(self, user_data: UserCreate) -> User:
        """Registra um novo usuário"""
        pass

    @abstractmethod
    async def authenticate_user(self, login_data: UserLogin) -> Optional[User]:
        """Autentica usuário"""
        pass

    @abstractmethod
    async def create_access_token(self, user: User) -> Token:
        """Cria token de acesso"""
        pass

    @abstractmethod
    async def verify_token(self, token: str) -> Optional[User]:
        """Verifica e decodifica token"""
        pass

    @abstractmethod
    def hash_password(self, password: str) -> str:
        """Hash da senha"""
        pass

    @abstractmethod
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica senha"""
        pass
