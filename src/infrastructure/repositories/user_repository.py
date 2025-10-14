"""
Implementação do repositório de usuários para MongoDB
"""
from typing import Optional, List
from datetime import datetime, timezone
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError
from src.domain.entities.user import User, UserCreate, UserUpdate
from src.domain.interfaces.user_repository import IUserRepository
from src.infrastructure.database.mongodb import get_database
from src.logger import get_logger

logger = get_logger("user_repository")


class MongoUserRepository(IUserRepository):
    """Repositório de usuários para MongoDB"""

    def __init__(self, database: AsyncIOMotorDatabase):
        self.database = database
        self.collection = database.users

    async def create_user(self, user_data: UserCreate) -> User:
        """Cria um novo usuário"""
        try:
            user_dict = user_data.model_dump()
            user_dict["created_at"] = datetime.now(timezone.utc)
            user_dict["updated_at"] = datetime.now(timezone.utc)
            user_dict["is_active"] = True
            
            result = await self.collection.insert_one(user_dict)
            
            created_user = await self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"👤 Usuário criado: {user_data.email}")
            
            # Converte _id para string
            created_user["_id"] = str(created_user["_id"])
            return User(**created_user)
            
        except DuplicateKeyError:
            logger.error(f"❌ Email já existe: {user_data.email}")
            raise ValueError("Email já está em uso")
        except Exception as e:
            logger.error(f"❌ Erro ao criar usuário: {e}")
            raise

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Obtém usuário por ID"""
        try:
            if not ObjectId.is_valid(user_id):
                return None
                
            user_doc = await self.collection.find_one({"_id": ObjectId(user_id)})
            
            if user_doc:
                # Converte _id para string
                user_doc["_id"] = str(user_doc["_id"])
                return User(**user_doc)
            return None
            
        except Exception as e:
            logger.error(f"❌ Erro ao buscar usuário por ID: {e}")
            return None

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Obtém usuário por email"""
        try:
            user_doc = await self.collection.find_one({"email": email})
            
            if user_doc:
                # Converte _id para string
                user_doc["_id"] = str(user_doc["_id"])
                return User(**user_doc)
            return None
            
        except Exception as e:
            logger.error(f"❌ Erro ao buscar usuário por email: {e}")
            return None

    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """Atualiza dados do usuário"""
        try:
            if not ObjectId.is_valid(user_id):
                return None

            update_data = {k: v for k, v in user_data.model_dump().items() if v is not None}
            if not update_data:
                return await self.get_user_by_id(user_id)
            
            update_data["updated_at"] = datetime.now(timezone.utc)
            
            result = await self.collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": update_data}
            )
            
            if result.modified_count:
                logger.info(f"👤 Usuário atualizado: {user_id}")
                return await self.get_user_by_id(user_id)
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Erro ao atualizar usuário: {e}")
            return None

    async def delete_user(self, user_id: str) -> bool:
        """Remove usuário (soft delete)"""
        try:
            if not ObjectId.is_valid(user_id):
                return False

            result = await self.collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
            )
            
            success = result.modified_count > 0
            if success:
                logger.info(f"🗑️ Usuário desativado: {user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Erro ao deletar usuário: {e}")
            return False

    async def list_users(self, skip: int = 0, limit: int = 100, company_id: Optional[str] = None) -> List[User]:
        """Lista usuários com paginação e filtro por empresa"""
        try:
            filter_query = {"is_active": True}
            
            if company_id:
                filter_query["company_id"] = company_id

            cursor = self.collection.find(filter_query).skip(skip).limit(limit)
            users = []
            
            async for user_doc in cursor:
                users.append(User(**user_doc))
            
            return users
            
        except Exception as e:
            logger.error(f"❌ Erro ao listar usuários: {e}")
            return []

    async def user_exists(self, email: str) -> bool:
        """Verifica se usuário existe pelo email"""
        try:
            count = await self.collection.count_documents({"email": email, "is_active": True})
            return count > 0
            
        except Exception as e:
            logger.error(f"❌ Erro ao verificar existência do usuário: {e}")
            return False


async def get_user_repository() -> MongoUserRepository:
    """Dependência para obter o repositório de usuários"""
    database = await get_database()
    return MongoUserRepository(database)