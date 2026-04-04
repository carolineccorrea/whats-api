from abc import ABC, abstractmethod
from typing import Any, Optional, Tuple

# teste


class ICacheService(ABC):
    @abstractmethod
    async def get(self, key: str) -> Optional[Tuple[float, Any]]:
        """Get value from cache"""
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, ttl: int) -> None:
        """Set value in cache with TTL"""
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        pass
