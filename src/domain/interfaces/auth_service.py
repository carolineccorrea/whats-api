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
        pass  # pragma: no cover

    @abstractmethod
    async def authenticate_user(self, login_data: UserLogin) -> Optional[User]:
        """Autentica usuário"""
        pass  # pragma: no cover

    @abstractmethod
    async def create_access_token(self, user: User) -> Token:
        """Cria token de acesso"""
        pass  # pragma: no cover

    @abstractmethod
    async def verify_token(self, token: str) -> Optional[User]:
        """Verifica e decodifica token"""
        pass  # pragma: no cover

    @abstractmethod
    def hash_password(self, password: str) -> str:
        """Hash da senha"""
        pass  # pragma: no cover

    @abstractmethod
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica senha"""
        pass  # pragma: no cover
