"""
Initialize Session Use Case
Responsabilidade: Aplicar lógica de inicialização de sessão
"""
from typing import Dict, Any, Optional
from src.domain.interfaces.session_initializer import ISessionInitializer
from src.logger import get_logger

logger = get_logger("initialize_session_usecase")


class InitializeSessionUseCase:
    """Use case para garantir que uma sessão está pronta para uso"""
    
    def __init__(self, session_initializer: ISessionInitializer):
        """
        Inicializar use case.
        
        Args:
            session_initializer: Implementação de ISessionInitializer
        """
        self.session_initializer = session_initializer
    
    async def execute(
        self,
        session_name: str,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executar inicialização de sessão.
        
        Args:
            session_name: Nome da sessão
            config: Configuração customizada (opcional)
            
        Returns:
            {
                'status': 'success' | 'error',
                'session_name': str,
                'session_status': 'STOPPED' | 'CONNECTED' | ...,
                'store_enabled': bool,
                'message': str
            }
        """
        logger.info(f"🚀 Iniciando sessão: {session_name}")
        
        try:
            result = await self.session_initializer.ensure_session_exists(
                session_name,
                config
            )
            
            if not result:
                return {
                    "status": "error",
                    "session_name": session_name,
                    "message": "Falha ao inicializar sessão"
                }
            
            # Verificar se store está habilitado
            store_enabled = (
                result.get("config", {})
                .get("noweb", {})
                .get("store", {})
                .get("enabled", False)
            )
            
            return {
                "status": "success",
                "session_name": result.get("name", session_name),
                "session_status": result.get("status", "UNKNOWN"),
                "store_enabled": store_enabled,
                "message": f"Sessão {session_name} inicializada com sucesso",
                "config": result.get("config", {})
            }
            
        except Exception as e:
            logger.error(f"❌ Erro na inicialização: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "session_name": session_name,
                "message": f"Erro: {str(e)}"
            }
