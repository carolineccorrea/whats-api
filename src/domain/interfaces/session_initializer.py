"""
Interface: Session Initializer
Responsabilidade: Definir contrato para inicialização de sessões
"""

from abc import ABC, abstractmethod
from typing import Any, Dict


class ISessionInitializer(ABC):
    """Interface para inicializadores de sessão"""

    @abstractmethod
    async def ensure_session_exists(
        self, session_name: str, config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Garantir que sessão existe com configuração especificada.

        Args:
            session_name: Nome da sessão (ex: 'default')
            config: Configuração desejada

        Returns:
            Dict com status da sessão
        """
        pass  # pragma: no cover

    @abstractmethod
    async def get_session_status(self, session_name: str) -> Dict[str, Any]:
        """Obter status da sessão"""
        pass  # pragma: no cover

    @abstractmethod
    async def delete_session(self, session_name: str) -> bool:
        """Deletar sessão"""
        pass  # pragma: no cover
