"""
Implementação do serviço de autenticação
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from src.domain.entities.user import User, UserCreate, UserLogin, Token, TokenData
from src.domain.interfaces.auth_service import IAuthService
from src.domain.interfaces.user_repository import IUserRepository
from src.config import settings
from src.logger import get_logger

logger = get_logger("auth_service")


class AuthService(IAuthService):
    """Serviço de autenticação"""

    def __init__(self, user_repository: IUserRepository):
        self.user_repository = user_repository

    async def register_user(self, user_data: UserCreate) -> User:
        """Registra um novo usuário"""
        try:
            # Verifica se email já existe
            if await self.user_repository.user_exists(user_data.email):
                raise ValueError("Email já está em uso")

            # Hash da senha
            hashed_password = self.hash_password(user_data.password)
            
            # Cria usuário com senha hasheada
            user_create_data = UserCreate(
                name=user_data.name,
                email=user_data.email,
                password=hashed_password,
                company_id=user_data.company_id
            )

            user = await self.user_repository.create_user(user_create_data)
            logger.info(f"🔐 Usuário registrado: {user_data.email}")
            
            return user

        except Exception as e:
            logger.error(f"❌ Erro ao registrar usuário: {e}")
            raise

    async def authenticate_user(self, login_data: UserLogin) -> Optional[User]:
        """Autentica usuário"""
        try:
            user = await self.user_repository.get_user_by_email(login_data.email)
            
            if not user:
                logger.warning(f"⚠️ Tentativa de login com email inexistente: {login_data.email}")
                return None

            if not user.is_active:
                logger.warning(f"⚠️ Tentativa de login com conta desativada: {login_data.email}")
                return None

            if not self.verify_password(login_data.password, user.password):
                logger.warning(f"⚠️ Tentativa de login com senha incorreta: {login_data.email}")
                return None

            logger.info(f"✅ Login realizado: {login_data.email}")
            return user

        except Exception as e:
            logger.error(f"❌ Erro na autenticação: {e}")
            return None

    async def create_access_token(self, user: User) -> Token:
        """Cria token de acesso"""
        try:
            # Dados do token
            token_data = {
                "sub": user.email,
                "user_id": str(user.id),
                "name": user.name,
                "company_id": user.company_id,
                "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES),
                "iat": datetime.now(timezone.utc),
            }

            # Cria o token
            access_token = jwt.encode(
                token_data,
                settings.JWT_SECRET_KEY,
                algorithm=settings.JWT_ALGORITHM
            )

            logger.info(f"🎫 Token criado para: {user.email}")
            
            return Token(access_token=access_token, token_type="bearer")

        except Exception as e:
            logger.error(f"❌ Erro ao criar token: {e}")
            raise

    async def verify_token(self, token: str) -> Optional[User]:
        """Verifica e decodifica token"""
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            
            email: str = payload.get("sub")
            if email is None:
                return None

            # Busca usuário
            user = await self.user_repository.get_user_by_email(email)
            if user is None or not user.is_active:
                return None

            return user

        except JWTError as e:
            logger.warning(f"⚠️ Token inválido: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Erro ao verificar token: {e}")
            return None

    def hash_password(self, password: str) -> str:
        """Hash da senha usando bcrypt"""
        try:
            salt = bcrypt.gensalt()
            hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
            return hashed.decode('utf-8')
        except Exception as e:
            logger.error(f"❌ Erro ao fazer hash da senha: {e}")
            raise

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica senha"""
        try:
            return bcrypt.checkpw(
                plain_password.encode('utf-8'),
                hashed_password.encode('utf-8')
            )
        except Exception as e:
            logger.error(f"❌ Erro ao verificar senha: {e}")
            return False