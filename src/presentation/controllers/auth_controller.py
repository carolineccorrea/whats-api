"""
Controller para autenticação de usuários
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from src.domain.entities.user import UserCreate, UserLogin, Token, UserResponse, User
from src.infrastructure.services.auth_service import AuthService
from src.infrastructure.repositories.user_repository import get_user_repository
from src.middleware.auth_middleware import get_auth_service, get_current_active_user
from src.logger import get_logger

logger = get_logger("auth_controller")

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", 
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="🔐 Registrar Novo Usuário",
    description="""
    Registra um novo usuário no sistema.
    
    **Campos obrigatórios:**
    - `name`: Nome completo (2-100 caracteres)
    - `email`: Email válido (único no sistema)
    - `password`: Senha (mínimo 6 caracteres)
    
    **Campos opcionais:**
    - `company_id`: ID da empresa do usuário
    
    **Retorna:** Dados do usuário criado (sem senha)
    """
)
async def register_user(
    user_data: UserCreate,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Registra um novo usuário"""
    try:
        user = await auth_service.register_user(user_data)
        
        # Converte para resposta (sem senha)
        return UserResponse(
            _id=str(user.id),
            name=user.name,
            email=user.email,
            company_id=user.company_id,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "Erro de validação",
                "message": str(e)
            }
        )
    except Exception as e:
        logger.error(f"❌ Erro no registro: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "error": "Erro interno do servidor",
                "message": "Não foi possível registrar o usuário. Tente novamente mais tarde."
            }
        )


@router.post("/login",
    response_model=Token,
    summary="🔑 Login de Usuário",
    description="""
    Autentica usuário e retorna token de acesso.
    
    **Campos obrigatórios:**
    - `email`: Email do usuário
    - `password`: Senha do usuário
    
    **Retorna:** Token de acesso JWT
    
    **Uso do Token:**
    ```
    Authorization: Bearer <access_token>
    ```
    """
)
async def login_user(
    login_data: UserLogin,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Faz login do usuário"""
    try:
        user = await auth_service.authenticate_user(login_data)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email ou senha incorretos"
            )
        
        token = await auth_service.create_access_token(user)
        return token
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro no login: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "error": "Erro interno do servidor",
                "message": "Não foi possível realizar o login. Tente novamente mais tarde."
            }
        )


@router.get("/me",
    response_model=UserResponse,
    summary="👤 Dados do Usuário Atual",
    description="""
    Retorna os dados do usuário atualmente autenticado.
    
    **Requer:** Token de autenticação válido
    
    **Retorna:** Dados completos do usuário (sem senha)
    """
)
async def get_current_user_data(
    current_user: User = Depends(get_current_active_user)
):
    """Retorna dados do usuário atual"""
    return UserResponse(
        _id=str(current_user.id),
        name=current_user.name,
        email=current_user.email,
        company_id=current_user.company_id,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )


@router.post("/refresh",
    response_model=Token,
    summary="🔄 Renovar Token",
    description="""
    Renova o token de acesso do usuário autenticado.
    
    **Requer:** Token de autenticação válido
    
    **Retorna:** Novo token de acesso JWT
    """
)
async def refresh_token(
    current_user: User = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Renova token de acesso"""
    try:
        token = await auth_service.create_access_token(current_user)
        return token
        
    except Exception as e:
        logger.error(f"❌ Erro ao renovar token: {e}")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={
                "error": "Erro interno do servidor",
                "message": "Não foi possível renovar o token. Tente novamente mais tarde."
            }
        )