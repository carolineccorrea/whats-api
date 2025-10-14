"""
Middleware e dependências de autenticação
"""
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from src.domain.entities.user import User
from src.infrastructure.services.auth_service import AuthService
from src.infrastructure.repositories.user_repository import get_user_repository
from src.logger import get_logger

logger = get_logger("auth_middleware")

# Security scheme
security = HTTPBearer()


async def get_auth_service() -> AuthService:
    """Dependência para obter o serviço de autenticação"""
    user_repository = await get_user_repository()
    return AuthService(user_repository)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> User:
    """
    Dependência para obter o usuário atual autenticado
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        token = credentials.credentials
        user = await auth_service.verify_token(token)
        
        if user is None:
            logger.warning("⚠️ Token inválido ou usuário não encontrado")
            raise credentials_exception
            
        return user

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro na verificação de credenciais: {e}")
        raise credentials_exception


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependência para obter usuário ativo atual
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


def get_optional_current_user():
    """
    Dependência opcional para obter usuário atual (pode ser None)
    """
    async def _get_optional_current_user(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
        auth_service: AuthService = Depends(get_auth_service)
    ) -> Optional[User]:
        if not credentials:
            return None
            
        try:
            token = credentials.credentials
            user = await auth_service.verify_token(token)
            return user
        except Exception as e:
            logger.warning(f"⚠️ Erro na verificação opcional de token: {e}")
            return None
    
    return _get_optional_current_user