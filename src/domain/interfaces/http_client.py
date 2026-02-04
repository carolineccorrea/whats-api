"""
Interface: HTTP Client
Responsabilidade: Abstrair requisições HTTP para qualquer implementação
Permite trocar httpx, requests, aiohttp sem mudar o resto do código
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class IHttpClient(ABC):
    """Interface abstrata para cliente HTTP"""
    
    @abstractmethod
    async def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 10.0
    ) -> Dict[str, Any]:
        """
        Fazer requisição GET.
        
        Args:
            url: URL completa
            headers: Headers HTTP opcionais
            timeout: Timeout em segundos
            
        Returns:
            Response JSON parseado
            
        Raises:
            HttpError: Em caso de erro HTTP
        """
        pass
    
    @abstractmethod
    async def post(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        timeout: float = 10.0
    ) -> Dict[str, Any]:
        """Fazer requisição POST"""
        pass
    
    @abstractmethod
    async def put(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        json: Optional[Dict[str, Any]] = None,
        timeout: float = 10.0
    ) -> Dict[str, Any]:
        """Fazer requisição PUT"""
        pass
    
    @abstractmethod
    async def delete(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: float = 10.0
    ) -> bool:
        """Fazer requisição DELETE"""
        pass
