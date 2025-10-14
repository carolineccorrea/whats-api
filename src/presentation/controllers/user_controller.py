"""
Controller para gerenciamento de usuários
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from src.domain.entities.user import User, UserUpdate, UserResponse
from src.infrastructure.repositories.user_repository import get_user_repository
from src.middleware.auth_middleware import get_current_active_user
from src.logger import get_logger

logger = get_logger("user_controller")

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/",
    response_model=List[UserResponse],
    summary="👥 Listar Usuários",
    description="""
    Lista todos os usuários do sistema com paginação.
    
    **Parâmetros opcionais:**
    - `skip`: Número de registros para pular (paginação)
    - `limit`: Limite de registros por página (max: 100)
    - `company_id`: Filtrar por empresa específica
    
    **Requer:** Autenticação
    
    **Retorna:** Lista de usuários (sem senhas)
    """
)
async def list_users(
    skip: int = Query(0, ge=0, description="Registros para pular"),
    limit: int = Query(50, ge=1, le=100, description="Limite por página"),
    company_id: Optional[str] = Query(None, description="Filtrar por empresa"),
    current_user: User = Depends(get_current_active_user),
    user_repository = Depends(get_user_repository)
):
    """Lista usuários com paginação"""
    try:
        users = await user_repository.list_users(skip=skip, limit=limit, company_id=company_id)
        
        return [
            UserResponse(
                _id=str(user.id),
                name=user.name,
                email=user.email,
                company_id=user.company_id,
                is_active=user.is_active,
                created_at=user.created_at,
                updated_at=user.updated_at
            )
            for user in users
        ]
        
    except Exception as e:
        logger.error(f"❌ Erro ao listar usuários: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.get("/{user_id}",
    response_model=UserResponse,
    summary="👤 Obter Usuário por ID",
    description="""
    Retorna dados de um usuário específico pelo ID.
    
    **Parâmetros:**
    - `user_id`: ID único do usuário
    
    **Requer:** Autenticação
    
    **Retorna:** Dados do usuário (sem senha)
    """
)
async def get_user_by_id(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    user_repository = Depends(get_user_repository)
):
    """Obtém usuário por ID"""
    try:
        user = await user_repository.get_user_by_id(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        return UserResponse(
            _id=str(user.id),
            name=user.name,
            email=user.email,
            company_id=user.company_id,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao obter usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.put("/{user_id}",
    response_model=UserResponse,
    summary="✏️ Atualizar Usuário",
    description="""
    Atualiza dados de um usuário específico.
    
    **Parâmetros:**
    - `user_id`: ID único do usuário
    
    **Campos atualizáveis:**
    - `name`: Novo nome
    - `email`: Novo email
    - `password`: Nova senha
    - `company_id`: Nova empresa
    - `is_active`: Status ativo/inativo
    
    **Requer:** Autenticação
    
    **Retorna:** Dados atualizados do usuário
    """
)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    current_user: User = Depends(get_current_active_user),
    user_repository = Depends(get_user_repository)
):
    """Atualiza dados do usuário"""
    try:
        # Hash da nova senha se fornecida
        if user_data.password:
            from src.infrastructure.services.auth_service import AuthService
            auth_service = AuthService(user_repository)
            user_data.password = auth_service.hash_password(user_data.password)
        
        updated_user = await user_repository.update_user(user_id, user_data)
        
        if not updated_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        return UserResponse(
            _id=str(updated_user.id),
            name=updated_user.name,
            email=updated_user.email,
            company_id=updated_user.company_id,
            is_active=updated_user.is_active,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao atualizar usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )


@router.delete("/{user_id}",
    summary="🗑️ Deletar Usuário",
    description="""
    Desativa um usuário no sistema (soft delete).
    
    **Parâmetros:**
    - `user_id`: ID único do usuário
    
    **Requer:** Autenticação
    
    **Retorna:** Confirmação da operação
    """
)
async def delete_user(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    user_repository = Depends(get_user_repository)
):
    """Desativa usuário (soft delete)"""
    try:
        success = await user_repository.delete_user(user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuário não encontrado"
            )
        
        return {"message": "Usuário desativado com sucesso"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao deletar usuário: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno do servidor"
        )