"""
MongoDB Data Repository
Repositório para dados persistentes que mudam pouco (contatos, fotos de perfil, etc.)

Usa company_id ou email como chave de particionamento para isolar dados de diferentes empresas.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from src.logger import get_logger

logger = get_logger("whatsapp_data_repository")


class WhatsAppDataRepository:
    """
    Repositório para dados do WhatsApp no MongoDB.

    Coleções:
    - whatsapp_contacts: Lista de contatos por company_id/session
    - whatsapp_pictures: Fotos de perfil por chat_id
    - whatsapp_chats: Dados de chat por company_id/session
    """

    # Coleções
    COLLECTION_CONTACTS = "whatsapp_contacts"
    COLLECTION_PICTURES = "whatsapp_pictures"
    COLLECTION_CHATS = "whatsapp_chats"
    COLLECTION_CHATS_INDEX = "whatsapp_chats_index"  # Um documento por chat (upsert por webhook)

    def __init__(self, database: AsyncIOMotorDatabase):
        self.db = database
        logger.info("📦 WhatsAppDataRepository inicializado")

    async def initialize(self):
        """Cria índices para busca rápida"""
        try:
            # Índices para contatos
            await self.db[self.COLLECTION_CONTACTS].create_index(
                [("company_id", 1), ("session", 1)], unique=True
            )

            # Índices para fotos
            await self.db[self.COLLECTION_PICTURES].create_index(
                [("company_id", 1), ("chat_id", 1)], unique=True
            )
            await self.db[self.COLLECTION_PICTURES].create_index("company_id")

            # Índices para chats (bulk)
            await self.db[self.COLLECTION_CHATS].create_index(
                [("company_id", 1), ("session", 1)], unique=True
            )

            # Índices para chats indexados por chat_id (upsert individual)
            await self.db[self.COLLECTION_CHATS_INDEX].create_index(
                [("session", 1), ("chat_id", 1)], unique=True
            )
            await self.db[self.COLLECTION_CHATS_INDEX].create_index(
                [("session", 1), ("timestamp", -1)]
            )

            logger.info("✅ Índices WhatsAppDataRepository criados")
        except Exception as e:
            logger.warning(f"⚠️ Erro ao criar índices (podem já existir): {e}")

    # ==========================================
    # Contatos
    # ==========================================

    async def get_contacts(
        self, company_id: str, session: str = "default"
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Busca lista de contatos salvos.

        Args:
            company_id: ID da empresa
            session: Nome da sessão WAHA

        Returns:
            Lista de contatos ou None
        """
        try:
            doc = await self.db[self.COLLECTION_CONTACTS].find_one(
                {"company_id": company_id, "session": session}
            )

            if doc:
                logger.info(
                    f"✅ Contatos encontrados: {company_id}/{session} ({len(doc.get('contacts', []))} contatos)"
                )
                return doc.get("contacts", [])

            logger.debug(f"Nenhum contato salvo para: {company_id}/{session}")
            return None

        except Exception as e:
            logger.error(f"❌ Erro ao buscar contatos: {e}")
            return None

    async def save_contacts(
        self, company_id: str, session: str, contacts: List[Dict[str, Any]]
    ) -> bool:
        """
        Salva lista de contatos.

        Args:
            company_id: ID da empresa
            session: Nome da sessão WAHA
            contacts: Lista de contatos
        """
        try:
            await self.db[self.COLLECTION_CONTACTS].update_one(
                {"company_id": company_id, "session": session},
                {
                    "$set": {
                        "company_id": company_id,
                        "session": session,
                        "contacts": contacts,
                        "count": len(contacts),
                        "updated_at": datetime.utcnow(),
                    }
                },
                upsert=True,
            )

            logger.info(f"✅ Contatos salvos: {company_id}/{session} ({len(contacts)} contatos)")
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar contatos: {e}")
            return False

    async def delete_contacts(self, company_id: str, session: str = None) -> int:
        """Deleta contatos de uma empresa/sessão"""
        try:
            query = {"company_id": company_id}
            if session:
                query["session"] = session

            result = await self.db[self.COLLECTION_CONTACTS].delete_many(query)
            logger.info(f"🗑️ Contatos deletados: {company_id} ({result.deleted_count} docs)")
            return result.deleted_count

        except Exception as e:
            logger.error(f"❌ Erro ao deletar contatos: {e}")
            return 0

    # ==========================================
    # Fotos de Perfil
    # ==========================================

    async def get_picture(self, company_id: str, chat_id: str) -> Optional[str]:
        """
        Busca foto de perfil salva.

        Args:
            company_id: ID da empresa
            chat_id: ID do chat

        Returns:
            URL da foto ou None
        """
        try:
            doc = await self.db[self.COLLECTION_PICTURES].find_one(
                {"company_id": company_id, "chat_id": chat_id}
            )

            if doc:
                return doc.get("picture_url")

            return None

        except Exception as e:
            logger.error(f"❌ Erro ao buscar foto: {e}")
            return None

    async def save_picture(self, company_id: str, chat_id: str, picture_url: str) -> bool:
        """
        Salva foto de perfil.
        """
        try:
            await self.db[self.COLLECTION_PICTURES].update_one(
                {"company_id": company_id, "chat_id": chat_id},
                {
                    "$set": {
                        "company_id": company_id,
                        "chat_id": chat_id,
                        "picture_url": picture_url,
                        "updated_at": datetime.utcnow(),
                    }
                },
                upsert=True,
            )
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar foto: {e}")
            return False

    async def get_pictures_bulk(self, company_id: str, chat_ids: List[str]) -> Dict[str, str]:
        """
        Busca múltiplas fotos de uma vez.

        Returns:
            Dicionário {chat_id: picture_url}
        """
        try:
            cursor = self.db[self.COLLECTION_PICTURES].find(
                {"company_id": company_id, "chat_id": {"$in": chat_ids}}
            )

            results = {}
            async for doc in cursor:
                results[doc["chat_id"]] = doc.get("picture_url")

            logger.debug(f"📸 Fotos encontradas: {len(results)}/{len(chat_ids)}")
            return results

        except Exception as e:
            logger.error(f"❌ Erro ao buscar fotos em bulk: {e}")
            return {}

    async def save_pictures_bulk(self, company_id: str, pictures: Dict[str, str]) -> int:
        """
        Salva múltiplas fotos de uma vez.

        Args:
            company_id: ID da empresa
            pictures: Dicionário {chat_id: picture_url}

        Returns:
            Número de fotos salvas
        """
        try:
            if not pictures:
                return 0

            from pymongo import UpdateOne

            bulk_ops = [
                UpdateOne(
                    {"company_id": company_id, "chat_id": chat_id},
                    {
                        "$set": {
                            "company_id": company_id,
                            "chat_id": chat_id,
                            "picture_url": picture_url,
                            "updated_at": datetime.utcnow(),
                        }
                    },
                    upsert=True,
                )
                for chat_id, picture_url in pictures.items()
            ]

            result = await self.db[self.COLLECTION_PICTURES].bulk_write(bulk_ops)
            saved = result.upserted_count + result.modified_count
            logger.info(f"📸 Fotos salvas: {saved}")
            return saved

        except Exception as e:
            logger.error(f"❌ Erro ao salvar fotos em bulk: {e}")
            return 0

    async def get_all_pictures(self, company_id: str) -> Dict[str, str]:
        """Busca todas as fotos de uma empresa"""
        try:
            cursor = self.db[self.COLLECTION_PICTURES].find({"company_id": company_id})

            results = {}
            async for doc in cursor:
                results[doc["chat_id"]] = doc.get("picture_url")

            return results

        except Exception as e:
            logger.error(f"❌ Erro ao buscar todas as fotos: {e}")
            return {}

    # ==========================================
    # Chats
    # ==========================================

    async def get_chats(
        self, company_id: str, session: str = "default"
    ) -> Optional[List[Dict[str, Any]]]:
        """Busca lista de chats salvos."""
        try:
            doc = await self.db[self.COLLECTION_CHATS].find_one(
                {"company_id": company_id, "session": session}
            )

            if doc:
                logger.info(f"✅ Chats encontrados: {company_id}/{session}")
                return doc.get("chats", [])

            return None

        except Exception as e:
            logger.error(f"❌ Erro ao buscar chats: {e}")
            return None

    async def save_chats(self, company_id: str, session: str, chats: List[Dict[str, Any]]) -> bool:
        """Salva lista de chats."""
        try:
            await self.db[self.COLLECTION_CHATS].update_one(
                {"company_id": company_id, "session": session},
                {
                    "$set": {
                        "company_id": company_id,
                        "session": session,
                        "chats": chats,
                        "count": len(chats),
                        "updated_at": datetime.utcnow(),
                    }
                },
                upsert=True,
            )

            logger.info(f"✅ Chats salvos: {company_id}/{session} ({len(chats)} chats)")
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao salvar chats: {e}")
            return False

    async def upsert_single_chat(
        self, session: str, chat: Dict[str, Any]
    ) -> bool:
        """
        Faz upsert de um único chat no índice persistente.
        Usado pelo webhook para salvar chats conforme mensagens chegam.
        """
        try:
            chat_id = chat.get("id") or chat.get("chatId")
            if not chat_id:
                return False

            await self.db[self.COLLECTION_CHATS_INDEX].update_one(
                {"session": session, "chat_id": chat_id},
                {
                    "$set": {
                        "session": session,
                        "chat_id": chat_id,
                        "name": chat.get("name") or chat.get("notifyName") or "Unknown",
                        "isGroup": chat.get("isGroup", "@g.us" in str(chat_id)),
                        "timestamp": chat.get("timestamp", 0),
                        "unreadCount": chat.get("unreadCount", 0),
                        "lastMessage": chat.get("lastMessage"),
                        "updated_at": datetime.utcnow(),
                    }
                },
                upsert=True,
            )
            logger.debug(f"✅ Chat indexado: {session}/{chat_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Erro ao upsert chat: {e}")
            return False

    async def get_indexed_chats(
        self, session: str, limit: int = 200
    ) -> List[Dict[str, Any]]:
        """
        Retorna chats do índice persistente (populado via webhook).
        Ordenados por timestamp desc (mais recentes primeiro).
        """
        try:
            cursor = (
                self.db[self.COLLECTION_CHATS_INDEX]
                .find({"session": session}, {"_id": 0})
                .sort("timestamp", -1)
                .limit(limit)
            )

            chats = []
            async for doc in cursor:
                chats.append({
                    "id": doc["chat_id"],
                    "name": doc.get("name", "Unknown"),
                    "isGroup": doc.get("isGroup", False),
                    "timestamp": doc.get("timestamp", 0),
                    "unreadCount": doc.get("unreadCount", 0),
                    "lastMessage": doc.get("lastMessage"),
                    "_fromCache": True,
                })

            logger.info(f"📦 {len(chats)} chats do índice MongoDB para sessão '{session}'")
            return chats

        except Exception as e:
            logger.error(f"❌ Erro ao buscar chats indexados: {e}")
            return []

    # ==========================================
    # Utilitários
    # ==========================================

    async def get_stats(self, company_id: str = None) -> Dict[str, Any]:
        """Retorna estatísticas dos dados armazenados"""
        try:
            query = {"company_id": company_id} if company_id else {}

            contacts_count = await self.db[self.COLLECTION_CONTACTS].count_documents(query)
            pictures_count = await self.db[self.COLLECTION_PICTURES].count_documents(query)
            chats_count = await self.db[self.COLLECTION_CHATS].count_documents(query)

            return {
                "company_id": company_id or "all",
                "contacts_documents": contacts_count,
                "pictures_count": pictures_count,
                "chats_documents": chats_count,
                "total_documents": contacts_count + pictures_count + chats_count,
            }
        except Exception as e:
            logger.error(f"❌ Erro ao obter stats: {e}")
            return {"error": str(e)}

    async def clear_company_data(self, company_id: str) -> Dict[str, int]:
        """Limpa todos os dados de uma empresa"""
        try:
            results = {}

            r1 = await self.db[self.COLLECTION_CONTACTS].delete_many({"company_id": company_id})
            results["contacts"] = r1.deleted_count

            r2 = await self.db[self.COLLECTION_PICTURES].delete_many({"company_id": company_id})
            results["pictures"] = r2.deleted_count

            r3 = await self.db[self.COLLECTION_CHATS].delete_many({"company_id": company_id})
            results["chats"] = r3.deleted_count

            logger.info(f"🗑️ Dados da empresa {company_id} limpos: {results}")
            return results

        except Exception as e:
            logger.error(f"❌ Erro ao limpar dados da empresa: {e}")
            return {}


# Instância global
_repository: Optional[WhatsAppDataRepository] = None


async def get_whatsapp_data_repository() -> WhatsAppDataRepository:
    """Obtém instância do repositório"""
    global _repository

    if _repository is None:
        from src.infrastructure.database.mongodb import MongoDB

        db = MongoDB.get_database()
        _repository = WhatsAppDataRepository(db)
        await _repository.initialize()

    return _repository


async def init_whatsapp_data_repository():
    """Inicializa o repositório (chamado no startup)"""
    repo = await get_whatsapp_data_repository()
    logger.info("✅ WhatsAppDataRepository inicializado e pronto")
    return repo
