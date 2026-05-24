"""Cache Repository Interface - Define o contrato para operações de cache."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class ICacheRepository(ABC):
    """Interface para operações de cache (Redis, memória, etc)."""

    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        """Busca valor do cache por chave."""
        pass  # pragma: no cover

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: int) -> bool:
        """Salva valor no cache com TTL."""
        pass  # pragma: no cover

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Remove valor do cache."""
        pass  # pragma: no cover

    @abstractmethod
    async def clear(self) -> bool:
        """Limpa todo o cache."""
        pass  # pragma: no cover

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """Verifica se chave existe no cache."""
        pass  # pragma: no cover

    @abstractmethod
    async def get_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do cache."""
        pass  # pragma: no cover


class IMessageCacheRepository(ABC):
    """Interface para cache de histórico de mensagens."""

    @abstractmethod
    async def save_message(self, company_id: str, chat_id: str, message: Dict[str, Any]) -> bool:
        """Salva mensagem no histórico do contato."""
        pass  # pragma: no cover

    @abstractmethod
    async def save_messages_bulk(
        self, company_id: str, chat_id: str, messages: List[Dict[str, Any]]
    ) -> int:
        """Salva múltiplas mensagens de uma vez."""
        pass  # pragma: no cover

    @abstractmethod
    async def get_history(
        self, company_id: str, chat_id: str, limit: int = 30
    ) -> Optional[List[Dict[str, Any]]]:
        """Busca histórico de mensagens de um contato."""
        pass  # pragma: no cover

    @abstractmethod
    async def get_message_count(self, company_id: str, chat_id: str) -> int:
        """Retorna quantidade de mensagens no cache para um contato."""
        pass  # pragma: no cover

    @abstractmethod
    async def clear_contact_history(self, company_id: str, chat_id: str) -> bool:
        """Remove histórico de um contato específico."""
        pass  # pragma: no cover

    @abstractmethod
    async def clear_company_history(self, company_id: str) -> int:
        """Remove todo histórico de uma empresa."""
        pass  # pragma: no cover

    @abstractmethod
    async def get_stats(self, company_id: Optional[str] = None) -> Dict[str, Any]:
        """Retorna estatísticas do cache de histórico."""
        pass  # pragma: no cover
