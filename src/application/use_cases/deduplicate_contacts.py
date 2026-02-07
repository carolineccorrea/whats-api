"""
Use Case: Deduplicar Contatos

Identifica e remove contatos duplicados que chegam da API WAHA.
"""

from typing import List, Dict, Any
from src.domain.utils.contact_deduplication import (
    ContactDeduplicator,
    get_contact_phone,
)
from src.infrastructure.repositories.whatsapp_data_repository import WhatsAppDataRepository
from src.logger import get_logger

logger = get_logger("deduplicate_contacts_usecase")


class DeduplicateContactsUseCase:
    """
    Remove contatos duplicados da lista persistida.
    
    Use quando suspeitar que há duplicatas ou periodicamente.
    """
    
    def __init__(self, data_repository: WhatsAppDataRepository):
        self.data_repository = data_repository
    
    async def execute(
        self,
        company_id: str,
        session: str = "default",
        auto_merge: bool = True,
        keep_history: bool = True
    ) -> Dict[str, Any]:
        """
        Deduplica contatos salvos no MongoDB.
        
        Args:
            company_id: ID da empresa
            session: Nome da sessão WAHA
            auto_merge: Se True, automaticamente merga duplicatas
            keep_history: Se True, mantém registro de original_ids
            
        Returns:
            {
                "original_count": int,
                "final_count": int,
                "duplicates_removed": int,
                "duplicates_found": [
                    {
                        "phone": "5524992567911",
                        "contacts": [...],
                        "merged_as": {...}
                    }
                ]
            }
        """
        logger.info(f"🔍 Iniciando deduplicação: {company_id}/{session}")
        
        # 1. Buscar contatos salvos
        contacts = await self.data_repository.get_contacts(company_id, session)
        
        if not contacts:
            logger.warning(f"⚠️ Nenhum contato encontrado")
            return {
                "original_count": 0,
                "final_count": 0,
                "duplicates_removed": 0,
                "duplicates_found": []
            }
        
        original_count = len(contacts)
        
        # 2. Encontrar duplicatas
        duplicates = ContactDeduplicator.find_duplicates(contacts)
        
        if not duplicates:
            logger.info(f"✅ Nenhuma duplicata encontrada")
            return {
                "original_count": original_count,
                "final_count": original_count,
                "duplicates_removed": 0,
                "duplicates_found": []
            }
        
        logger.warning(
            f"⚠️ Encontradas {len(duplicates)} grupos de duplicatas"
        )
        for dup_group in duplicates:
            names = [c.get("name") for c in dup_group]
            logger.warning(f"   - {names}")
        
        # 3. Se não auto-merge, retornar lista de duplicatas encontradas
        if not auto_merge:
            duplicates_info = []
            for dup_group in duplicates:
                phone = get_contact_phone(dup_group[0])
                duplicates_info.append({
                    "phone": phone,
                    "contacts": dup_group,
                    "names": [c.get("name") for c in dup_group]
                })
            
            return {
                "original_count": original_count,
                "final_count": original_count,
                "duplicates_removed": 0,
                "duplicates_found": duplicates_info,
                "message": "Duplicatas encontradas mas não foram merged (auto_merge=False)"
            }
        
        # 4. Auto-merge: deduplicar
        deduped_contacts = ContactDeduplicator.deduplicate_contacts(
            contacts,
            keep_history=keep_history
        )
        
        final_count = len(deduped_contacts)
        removed_count = original_count - final_count
        
        # 5. Salvar contatos deduplicated
        await self.data_repository.save_contacts(
            company_id=company_id,
            session=session,
            contacts=deduped_contacts
        )
        
        # 6. Gerar relatório
        duplicates_info = []
        for dup_group in duplicates:
            phone = get_contact_phone(dup_group[0])
            merged = ContactDeduplicator.merge_contacts(dup_group)
            duplicates_info.append({
                "phone": phone,
                "original_contacts": dup_group,
                "names": [c.get("name") for c in dup_group],
                "merged_as": merged.get("name"),
                "merged_id": merged.get("id")
            })
        
        logger.info(
            f"✅ Deduplicação completa: {original_count} -> {final_count} "
            f"({removed_count} duplicatas removidas)"
        )
        
        return {
            "original_count": original_count,
            "final_count": final_count,
            "duplicates_removed": removed_count,
            "duplicates_found": duplicates_info
        }
    
    async def analyze_only(
        self,
        company_id: str,
        session: str = "default"
    ) -> Dict[str, Any]:
        """
        Apenas analisa duplicatas sem fazer mudanças.
        Útil para revisar antes de aplicar.
        """
        return await self.execute(
            company_id=company_id,
            session=session,
            auto_merge=False,
            keep_history=True
        )
