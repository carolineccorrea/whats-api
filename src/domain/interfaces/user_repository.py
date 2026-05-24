"""
Interface do repositório de usuários
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.user import User, UserCreate, UserUpdate


class IUserRepository(ABC):
    """Interface para repositório de usuários"""

    @abstractmethod
    async def create_user(self, user_data: UserCreate) -> User:
        """Cria um novo usuário"""
        pass  # pragma: no cover

    @abstractmethod
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Obtém usuário por ID"""
        pass  # pragma: no cover

    @abstractmethod
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Obtém usuário por email"""
        pass  # pragma: no cover

    @abstractmethod
    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """Atualiza dados do usuário"""
        pass  # pragma: no cover

    @abstractmethod
    async def delete_user(self, user_id: str) -> bool:
        """Remove usuário"""
        pass  # pragma: no cover

    @abstractmethod
    async def list_users(
        self, skip: int = 0, limit: int = 100, company_id: Optional[str] = None
    ) -> List[User]:
        """Lista usuários com paginação e filtro por empresa"""
        pass  # pragma: no cover

    @abstractmethod
    async def user_exists(self, email: str) -> bool:
        """Verifica se usuário existe pelo email"""
        pass  # pragma: no cover
