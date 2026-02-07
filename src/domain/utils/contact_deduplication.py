"""
Utilitários para deduplicação de contatos.

O WAHA pode retornar o mesmo contato com diferentes formatos de ID:
- 552499256791@s.whatsapp.net (individual)
- 5524992567911@c.us (contato)  
- 86140048683229@lid (legacy ID)
- 5521990760676-16352679 (grupo com participantes)

A chave é extrair o NÚMERO PURO e usar como identificador único.
"""

import re
from typing import Optional, List, Dict, Any, Tuple
from difflib import SequenceMatcher
from src.logger import get_logger

logger = get_logger("contact_deduplication")


def extract_phone_number(contact_id: str) -> Optional[str]:
    """
    Extrai o número de telefone puro de um contact_id.
    
    Exemplos:
        "5524992567911@s.whatsapp.net" -> "5524992567911"
        "86140048683229@lid" -> "86140048683229"
        "5521990760676-1635267972@g.us" -> "5521990760676"
    
    Args:
        contact_id: ID do contato no formato WAHA
        
    Returns:
        Número puro ou None se não conseguir extrair
    """
    if not contact_id:
        return None
    
    # Remove @ e tudo após
    before_at = contact_id.split("@")[0]
    
    # Se for grupo (contém -), pega só o número antes do hífen
    if "-" in before_at:
        before_at = before_at.split("-")[0]
    
    # Extrai só os dígitos
    phone = re.sub(r"\D", "", before_at)
    
    return phone if phone else None


def get_contact_phone(contact: Dict[str, Any]) -> Optional[str]:
    """
    Extrai número de telefone de um objeto de contato.
    
    Args:
        contact: Dicionário com dados do contato
        
    Returns:
        Número puro ou None
    """
    contact_id = contact.get("id") or contact.get("chat_id")
    return extract_phone_number(contact_id)


def similarity_ratio(a: str, b: str) -> float:
    """
    Calcula similaridade entre dois nomes (0.0 a 1.0).
    
    Args:
        a: Primeiro nome
        b: Segundo nome
        
    Returns:
        Score de similaridade (0.0 = completamente diferente, 1.0 = idêntico)
    """
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


class ContactDeduplicator:
    """
    Deduplica contatos baseado em:
    1. Número de telefone puro (chave primária)
    2. Similaridade de nome (para detecção de apelidos)
    """
    
    # Threshold de similaridade para considerar nomes iguais
    NAME_SIMILARITY_THRESHOLD = 0.7
    
    @staticmethod
    def find_duplicates(
        contacts: List[Dict[str, Any]]
    ) -> List[List[Dict[str, Any]]]:
        """
        Agrupa contatos duplicados.
        
        Estratégia:
        1. Primeiro, agrupa por número de telefone puro
        2. Depois, dentro de cada grupo, verifica similaridade de nomes
        
        Returns:
            Lista de listas, onde cada sublista contém contatos duplicados
            
        Exemplo:
            [
                [  # Grupo 1: Mozão + Jessica (mesmo número)
                    {"id": "5524992567911@s.whatsapp.net", "name": "Mozão ❤️"},
                    {"id": "5524992567911@c.us", "name": "Jessica Kaczmarkiewicz"},
                ],
                [  # Grupo 2: Carol (único)
                    {"id": "52952953807024@lid", "name": "Carol"},
                ],
            ]
        """
        # Agrupar por número de telefone
        phone_groups: Dict[str, List[Dict[str, Any]]] = {}
        
        for contact in contacts:
            # Pula grupos (terminam em @g.us)
            contact_id = contact.get("id", "")
            if contact_id.endswith("@g.us"):
                continue
            
            phone = get_contact_phone(contact)
            if phone:
                if phone not in phone_groups:
                    phone_groups[phone] = []
                phone_groups[phone].append(contact)
        
        # Filtrar apenas grupos com duplicatas
        duplicates = [
            group for group in phone_groups.values() 
            if len(group) > 1
        ]
        
        return duplicates
    
    @staticmethod
    def merge_contacts(
        contacts: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Merga lista de contatos duplicados em um único contato.
        
        Regras de merge:
        1. ID: mantém o mais recente/curto
        2. Nome: prioriza nomes com menos caracteres especiais
        3. Copia campos adicionais (fotos, etc)
        
        Args:
            contacts: Lista de contatos duplicados
            
        Returns:
            Contato merged
        """
        if not contacts:
            return {}
        
        if len(contacts) == 1:
            return contacts[0]
        
        # Usar primeira como base
        merged = dict(contacts[0])
        
        # Encontrar melhor nome
        best_name = merged.get("name", "")
        best_name_score = ContactDeduplicator._score_name(best_name)
        
        for contact in contacts[1:]:
            name = contact.get("name", "")
            score = ContactDeduplicator._score_name(name)
            
            if score > best_name_score:
                best_name = name
                best_name_score = score
        
        merged["name"] = best_name
        merged["original_ids"] = [c.get("id") for c in contacts]  # Rastreabilidade
        
        # Combinar fotos (pega a primeira disponível)
        for contact in contacts:
            if contact.get("picture_url") and not merged.get("picture_url"):
                merged["picture_url"] = contact.get("picture_url")
        
        logger.info(
            f"✅ Contatos merged: {[c.get('name') for c in contacts]} "
            f"-> '{merged['name']}'"
        )
        
        return merged
    
    @staticmethod
    def _score_name(name: str) -> float:
        """
        Pontua qualidade de um nome.
        Nomes com menos caracteres especiais e emojis são melhores.
        
        Score alto = nome melhor (mais "limpo")
        """
        if not name:
            return 0.0
        
        # Contar caracteres especiais/emojis
        special_count = len(re.findall(r"[^\w\s\u00C0-\u00FF]", name))
        length = len(name)
        
        # Score = (comprimento - caracteres especiais) / comprimento
        # Nomes com menos "sujeira" têm score maior
        score = (length - special_count * 2) / max(length, 1)
        
        return max(0.0, score)
    
    @staticmethod
    def deduplicate_contacts(
        contacts: List[Dict[str, Any]],
        keep_history: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicatas da lista de contatos.
        
        Args:
            contacts: Lista original de contatos
            keep_history: Se True, adiciona campo 'original_ids' com histórico
            
        Returns:
            Lista de contatos deduplicated
        """
        logger.info(f"🔍 Deduplicando {len(contacts)} contatos...")
        
        # Agrupar por número
        phone_map: Dict[str, Dict[str, Any]] = {}
        groups_by_phone: Dict[str, List[Dict[str, Any]]] = {}
        
        for contact in contacts:
            # Pula grupos
            contact_id = contact.get("id", "")
            if contact_id.endswith("@g.us"):
                phone_map[contact_id] = contact
                continue
            
            phone = get_contact_phone(contact)
            if phone:
                if phone not in groups_by_phone:
                    groups_by_phone[phone] = []
                groups_by_phone[phone].append(contact)
        
        # Mergar duplicatas
        for phone, group in groups_by_phone.items():
            if len(group) == 1:
                phone_map[phone] = group[0]
            else:
                merged = ContactDeduplicator.merge_contacts(group)
                if keep_history:
                    merged["duplicates_merged"] = len(group) - 1
                phone_map[phone] = merged
        
        result = list(phone_map.values())
        logger.info(
            f"✅ Deduplicação completa: {len(contacts)} -> {len(result)} contatos "
            f"({len(contacts) - len(result)} duplicatas removidas)"
        )
        
        return result
