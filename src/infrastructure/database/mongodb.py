"""
Conexão e configuração do MongoDB
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.server_api import ServerApi
from src.config import settings
from src.logger import get_logger

logger = get_logger("mongodb")


class MongoDB:
    """Classe para gerenciar conexão com MongoDB"""
    
    client: AsyncIOMotorClient = None
    database: AsyncIOMotorDatabase = None

    @classmethod
    async def connect_to_mongo(cls):
        """Conecta ao MongoDB"""
        try:
            logger.info(f"🔗 Conectando ao MongoDB: {settings.MONGODB_URL}")
            
            cls.client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                server_api=ServerApi('1'),
                maxPoolSize=10,
                minPoolSize=1,
                maxIdleTimeMS=30000,
                waitQueueTimeoutMS=5000,
            )
            
            cls.database = cls.client[settings.MONGODB_DATABASE]
            
            # Testa a conexão
            await cls.client.admin.command('ping')
            logger.info(f"✅ Conectado ao MongoDB - Database: {settings.MONGODB_DATABASE}")
            
            # Cria índices
            await cls._create_indexes()
            
        except Exception as e:
            logger.error(f"❌ Erro ao conectar ao MongoDB: {e}")
            raise

    @classmethod
    async def close_mongo_connection(cls):
        """Fecha conexão com MongoDB"""
        try:
            if cls.client:
                cls.client.close()
                logger.info("🔌 Conexão MongoDB fechada")
        except Exception as e:
            logger.error(f"❌ Erro ao fechar conexão MongoDB: {e}")

    @classmethod
    async def _create_indexes(cls):
        """Cria índices necessários no banco"""
        try:
            # Índice único para email dos usuários
            await cls.database.users.create_index("email", unique=True)
            logger.info("📋 Índices criados com sucesso")
        except Exception as e:
            logger.error(f"❌ Erro ao criar índices: {e}")

    @classmethod
    def get_database(cls) -> AsyncIOMotorDatabase:
        """Retorna instância do banco de dados"""
        if cls.database is None:
            raise RuntimeError("Database não está conectado")
        return cls.database


# Instância global
mongodb = MongoDB()


async def get_database() -> AsyncIOMotorDatabase:
    """Dependência para obter o banco de dados"""
    return mongodb.get_database()


async def init_database():
    """Inicializa conexão com o banco"""
    await mongodb.connect_to_mongo()


async def close_database():
    """Fecha conexão com o banco"""
    await mongodb.close_mongo_connection()