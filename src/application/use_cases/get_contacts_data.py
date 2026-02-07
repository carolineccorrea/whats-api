"""
Use Case: Buscar Contatos com Dados Persistentes
Usa MongoDB para armazenar lista de contatos e fotos de perfil.
Reduz requisições desnecessárias para dados que mudam pouco.
"""
from typing import List, Dict, Any
from src.domain.interfaces.whatsapp_service import IWhatsAppService
from src.infrastructure.repositories.whatsapp_data_repository import WhatsAppDataRepository
from src.domain.utils.contact_deduplication import ContactDeduplicator
from src.logger import get_logger
import asyncio

logger = get_logger("get_contacts_usecase")


class GetContactsWithDataUseCase:
    """
    Busca contatos com dados persistentes no MongoDB.

    Estratégia:
    1. Verifica se há contatos salvos para a empresa/sessão
    2. Se houver dados salvos, retorna imediatamente
    3. Se não houver, busca do WAHA e salva no MongoDB
    4. Fotos são salvas separadamente
    """

    def __init__(
        self,
        whatsapp_service: IWhatsAppService,
        data_repository: WhatsAppDataRepository
    ):
        self.whatsapp_service = whatsapp_service
        self.data_repository = data_repository

    async def execute(
        self,
        company_id: str,
        session: str = "default",
        include_pictures: bool = False,
        force_refresh: bool = False
    ) -> Dict[str, Any]:
        """
        Busca contatos com persistência.

        Args:
            company_id: ID da empresa (chave de particionamento)
            session: Nome da sessão WAHA
            include_pictures: Se deve incluir fotos de perfil
            force_refresh: Força atualização buscando do WAHA

        Returns:
            {
                "contacts": [...],
                "from_database": bool,
                "count": int,
                "pictures": {...}  # Se include_pictures=True
            }
        """
        logger.info(f"🔍 Buscando contatos: company={company_id}, session={session}")

        result = {
            "contacts": [],
            "from_database": False,
            "count": 0
        }

        saved_contacts_map: Dict[str, str] = {}

        # 1. Tentar banco primeiro (se não forçar refresh)
        if not force_refresh:
            saved_contacts = await self.data_repository.get_contacts(company_id, session)

            if saved_contacts:
                logger.info(f"✅ Usando dados salvos: {len(saved_contacts)} contatos")

                # Normalizar dados salvos (name/is_group)
                normalized_contacts = []
                has_changes = False
                for contact in saved_contacts:
                    contact_id = contact.get("id")
                    name = contact.get("name")
                    is_group = contact.get("is_group")

                    if contact_id and name not in (None, "", "Unknown"):
                        saved_contacts_map[contact_id] = name

                    if contact_id and str(contact_id).endswith("@g.us"):
                        if is_group is not True:
                            is_group = True
                            has_changes = True
                    elif is_group is None:
                        is_group = False

                    if name in (None, "", "Unknown") and contact_id:
                        name = contact_id
                        has_changes = True

                    normalized_contacts.append({
                        **contact,
                        "name": name,
                        "is_group": bool(is_group)
                    })

                if has_changes:
                    await self.data_repository.save_contacts(
                        company_id=company_id,
                        session=session,
                        contacts=normalized_contacts
                    )

                result["contacts"] = normalized_contacts
                result["from_database"] = True
                result["count"] = len(normalized_contacts)

                # Se precisa de fotos, buscar do banco também
                if include_pictures:
                    result["pictures"] = await self._get_saved_pictures(
                        company_id,
                        [c.get("id") for c in saved_contacts if c.get("id")]
                    )

                return result

        # Se não houver mapa ainda, tentar buscar nomes salvos
        if not saved_contacts_map:
            existing_contacts = await self.data_repository.get_contacts(company_id, session)
            if existing_contacts:
                for contact in existing_contacts:
                    contact_id = contact.get("id")
                    name = contact.get("name")
                    if contact_id and name not in (None, "", "Unknown"):
                        saved_contacts_map[contact_id] = name

        # 2. Buscar do WAHA
        logger.info("📡 Buscando contatos do WAHA...")
        try:
            chats = await self.whatsapp_service.get_chats(session)

            if not chats:
                logger.warning("⚠️ Nenhum contato encontrado")
                return result

            # Converter para dicionários seralizáveis
            contacts = []
            for chat in chats:
                if isinstance(chat, dict):
                    chat_id = chat.get("id")
                    name = chat.get("name")
                    is_group = chat.get("is_group", chat.get("isGroup"))
                    unread_count = chat.get("unread_count", chat.get("unreadCount", 0))
                    last_message_at = chat.get("last_message_at")
                else:
                    chat_id = chat.id
                    name = chat.name
                    is_group = getattr(chat, 'is_group', None)
                    unread_count = getattr(chat, 'unread_count', 0)
                    last_message_at = getattr(chat, 'last_message_at', None)

                if chat_id and str(chat_id).endswith("@g.us"):
                    is_group = True
                elif is_group is None:
                    is_group = False

                if name in (None, "", "Unknown") and chat_id:
                    name = saved_contacts_map.get(chat_id, chat_id)

                contact_data = {
                    "id": chat_id,
                    "name": name or chat_id,  # Fallback para ID se name for null
                    "is_group": bool(is_group),
                    "unread_count": unread_count,
                    "last_message_at": last_message_at,
                }
                contacts.append(contact_data)

            # 3. Deduplicar contatos (remove duplicatas do mesmo número)
            logger.info("🔍 Verificando duplicatas...")
            contacts_deduped = ContactDeduplicator.deduplicate_contacts(
                contacts,
                keep_history=True
            )
            
            # 4. Salvar no MongoDB
            await self.data_repository.save_contacts(
                company_id=company_id,
                session=session,
                contacts=contacts_deduped
            )

            result["contacts"] = contacts_deduped
            result["count"] = len(contacts_deduped)
            result["duplicates_removed"] = len(contacts) - len(contacts_deduped)

            # 5. Buscar fotos se necessário
            if include_pictures:
                result["pictures"] = await self._fetch_and_save_pictures(
                    company_id,
                    session,
                    contacts_deduped
                )

            logger.info(f"✅ Contatos salvos no MongoDB: {len(contacts_deduped)} "
                       f"({result['duplicates_removed']} duplicatas removidas)")
            return result

        except Exception as e:
            logger.error(f"❌ Erro ao buscar contatos: {e}", exc_info=True)
            raise

    async def _get_saved_pictures(
        self,
        company_id: str,
        chat_ids: List[str]
    ) -> Dict[str, str]:
        """Busca fotos salvas do MongoDB"""
        return await self.data_repository.get_pictures_bulk(company_id, chat_ids)

    async def _fetch_and_save_pictures(
        self,
        company_id: str,
        session: str,
        contacts: List[Dict[str, Any]],
        concurrency: int = 5
    ) -> Dict[str, str]:
        """
        Busca fotos do WAHA e salva no MongoDB.
        Usa dados salvos para evitar requisições repetidas.
        """
        chat_ids = [c.get("id") for c in contacts if c.get("id")]

        # Primeiro, verificar quais já estão salvas
        saved_pictures = await self.data_repository.get_pictures_bulk(company_id, chat_ids)

        # Identificar quais faltam
        missing_ids = [cid for cid in chat_ids if cid not in saved_pictures]

        if not missing_ids:
            logger.info(f"📸 Todas as {len(chat_ids)} fotos já estão salvas")
            return saved_pictures

        logger.info(f"📸 Buscando {len(missing_ids)} fotos faltantes...")

        # Buscar fotos faltantes com concorrência
        sem = asyncio.Semaphore(concurrency)
        new_pictures = {}

        async def fetch_one(chat_id: str):
            async with sem:
                try:
                    result = await self.whatsapp_service.get_chat_picture(session, chat_id)
                    if result and "picture" in result:
                        return chat_id, result["picture"]
                except Exception as e:
                    logger.debug(f"Erro ao buscar foto {chat_id}: {e}")
                return chat_id, None

        tasks = [fetch_one(cid) for cid in missing_ids]
        results = await asyncio.gather(*tasks)

        for chat_id, picture_url in results:
            if picture_url:
                new_pictures[chat_id] = picture_url

        # Salvar novas fotos no MongoDB
        if new_pictures:
            await self.data_repository.save_pictures_bulk(
                company_id=company_id,
                pictures=new_pictures
            )
            logger.info(f"📸 {len(new_pictures)} novas fotos salvas")

        # Combinar salvas + novas
        all_pictures = {**saved_pictures, **new_pictures}
        return all_pictures


class SyncContactsUseCase:
    """
    Sincroniza contatos do WAHA para o MongoDB.
    Use quando precisar atualizar os dados.
    """

    def __init__(
        self,
        whatsapp_service: IWhatsAppService,
        data_repository: WhatsAppDataRepository
    ):
        self.whatsapp_service = whatsapp_service
        self.data_repository = data_repository

    async def execute(
        self,
        company_id: str,
        session: str = "default",
        sync_pictures: bool = True
    ) -> Dict[str, Any]:
        """
        Força sincronização de contatos do WAHA.

        Returns:
            {"synced_contacts": int, "synced_pictures": int}
        """
        logger.info(f"🔄 Sincronizando contatos: company={company_id}, session={session}")

        # Preservar nomes existentes quando WAHA não retorna nome
        saved_contacts_map: Dict[str, str] = {}
        existing_contacts = await self.data_repository.get_contacts(company_id, session)
        if existing_contacts:
            for contact in existing_contacts:
                contact_id = contact.get("id")
                name = contact.get("name")
                if contact_id and name not in (None, "", "Unknown"):
                    saved_contacts_map[contact_id] = name

        # Buscar do WAHA
        chats = await self.whatsapp_service.get_chats(session)

        if not chats:
            return {"synced_contacts": 0, "synced_pictures": 0}

        # Converter para dicionários
        contacts = []
        for chat in chats:
            if isinstance(chat, dict):
                chat_id = chat.get("id")
                name = chat.get("name")
                is_group = chat.get("is_group", chat.get("isGroup"))
                unread_count = chat.get("unread_count", chat.get("unreadCount", 0))
            else:
                chat_id = chat.id
                name = chat.name
                is_group = getattr(chat, 'is_group', None)
                unread_count = getattr(chat, 'unread_count', 0)

            if chat_id and str(chat_id).endswith("@g.us"):
                is_group = True
            elif is_group is None:
                is_group = False

            if name in (None, "", "Unknown") and chat_id:
                name = saved_contacts_map.get(chat_id, chat_id)

            contacts.append({
                "id": chat_id,
                "name": name or chat_id,  # Fallback para ID se name for null
                "is_group": bool(is_group),
                "unread_count": unread_count,
            })

        # Deduplicar contatos
        logger.info("🔍 Verificando duplicatas...")
        contacts_deduped = ContactDeduplicator.deduplicate_contacts(
            contacts,
            keep_history=True
        )

        # Salvar contatos deduplicated
        await self.data_repository.save_contacts(company_id, session, contacts_deduped)

        synced_pictures = 0

        # Sincronizar fotos se solicitado
        if sync_pictures:
            pictures = {}
            for chat in chats:
                try:
                    chat_id = chat.get("id") if isinstance(chat, dict) else chat.id
                    result = await self.whatsapp_service.get_chat_picture(session, chat_id)
                    if result and "picture" in result:
                        pictures[chat_id] = result["picture"]
                except:
                    pass

            if pictures:
                synced_pictures = await self.data_repository.save_pictures_bulk(company_id, pictures)

        duplicates_removed = len(contacts) - len(contacts_deduped)
        logger.info(
            f"✅ Sincronização completa: {len(contacts_deduped)} contatos "
            f"({duplicates_removed} duplicatas removidas), {synced_pictures} fotos"
        )

        return {
            "synced_contacts": len(contacts_deduped),
            "synced_pictures": synced_pictures,
            "duplicates_removed": duplicates_removed
        }
