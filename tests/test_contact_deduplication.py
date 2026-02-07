"""
Testes para deduplicação de contatos
"""

import pytest
from src.domain.utils.contact_deduplication import (
    extract_phone_number,
    get_contact_phone,
    ContactDeduplicator,
)


class TestExtractPhoneNumber:
    """Testa extração de número de telefone"""
    
    def test_extract_s_whatsapp_net(self):
        """Extrai de formato @s.whatsapp.net"""
        phone = extract_phone_number("5524992567911@s.whatsapp.net")
        assert phone == "5524992567911"
    
    def test_extract_c_us(self):
        """Extrai de formato @c.us"""
        phone = extract_phone_number("5524992567911@c.us")
        assert phone == "5524992567911"
    
    def test_extract_lid(self):
        """Extrai de formato @lid"""
        phone = extract_phone_number("86140048683229@lid")
        assert phone == "86140048683229"
    
    def test_extract_group_id(self):
        """Extrai de grupo (com hífen)"""
        phone = extract_phone_number("5521964420866-1635267972@g.us")
        assert phone == "5521964420866"
    
    def test_extract_empty(self):
        """Retorna None para entrada vazia"""
        assert extract_phone_number("") is None
        assert extract_phone_number(None) is None
    
    def test_extract_invalid(self):
        """Retorna None para entrada inválida"""
        assert extract_phone_number("@g.us") is None
        assert extract_phone_number("invalid") is None


class TestContactDeduplicator:
    """Testa deduplicação de contatos"""
    
    def test_find_duplicates_mozao_jessica(self):
        """Encontra duplicatas: Mozão e Jessica (mesmo número)"""
        contacts = [
            {
                "id": "5524992567911@s.whatsapp.net",
                "name": "Mozão ❤️",
                "is_group": False
            },
            {
                "id": "5524992567911@c.us",
                "name": "Jessica Kaczmarkiewicz",
                "is_group": False
            },
        ]
        
        duplicates = ContactDeduplicator.find_duplicates(contacts)
        
        assert len(duplicates) == 1
        assert len(duplicates[0]) == 2
        names = [c.get("name") for c in duplicates[0]]
        assert "Mozão ❤️" in names
        assert "Jessica Kaczmarkiewicz" in names
    
    def test_find_no_duplicates(self):
        """Não encontra duplicatas quando não há"""
        contacts = [
            {
                "id": "52952953807024@lid",
                "name": "Carol",
                "is_group": False
            },
            {
                "id": "5521964577032@c.us",
                "name": "Leo andrade",
                "is_group": False
            },
        ]
        
        duplicates = ContactDeduplicator.find_duplicates(contacts)
        
        assert len(duplicates) == 0
    
    def test_find_duplicates_ignores_groups(self):
        """Ignora grupos na deduplicação"""
        contacts = [
            {
                "id": "5521981964919-1631628868@g.us",
                "name": "Grupo 1",
                "is_group": True
            },
            {
                "id": "5521981964919-1631628868@g.us",
                "name": "Grupo 1",
                "is_group": True
            },
        ]
        
        duplicates = ContactDeduplicator.find_duplicates(contacts)
        
        # Grupos não são considerados duplicatas
        assert len(duplicates) == 0
    
    def test_merge_contacts_picks_best_name(self):
        """Merge escolhe o nome mais limpo"""
        contacts = [
            {
                "id": "5524992567911@s.whatsapp.net",
                "name": "Mozão ❤️",  # Tem emoji
            },
            {
                "id": "5524992567911@c.us",
                "name": "Jessica",  # Mais limpo
            },
        ]
        
        merged = ContactDeduplicator.merge_contacts(contacts)
        
        # "Jessica" é mais limpo que "Mozão ❤️"
        assert merged["name"] == "Jessica"
        assert len(merged.get("original_ids", [])) == 2
    
    def test_deduplicate_contacts_full_flow(self):
        """Testa fluxo completo de deduplicação"""
        contacts = [
            {
                "id": "5524992567911@s.whatsapp.net",
                "name": "Mozão ❤️",
                "is_group": False,
                "unread_count": 0,
            },
            {
                "id": "5524992567911@c.us",
                "name": "Jessica Kaczmarkiewicz",
                "is_group": False,
                "unread_count": 2,
            },
            {
                "id": "52952953807024@lid",
                "name": "Carol",
                "is_group": False,
                "unread_count": 0,
            },
            {
                "id": "5521981964919-1631628868@g.us",
                "name": "Grupo 1",
                "is_group": True,
                "unread_count": 5,
            },
        ]
        
        result = ContactDeduplicator.deduplicate_contacts(contacts, keep_history=True)
        
        # 4 contatos originais -> 3 (1 duplicata removida)
        assert len(result) == 3
        
        # Verificar que o duplicado foi merged
        deduped_names = [c.get("name") for c in result]
        # Não deve ter "Mozão" e "Jessica" separados
        assert "Mozão ❤️" not in deduped_names or "Jessica Kaczmarkiewicz" not in deduped_names
        
        # Grupo deve permanecer
        assert "Grupo 1" in deduped_names
        # Carol deve permanecer
        assert "Carol" in deduped_names
    
    def test_score_name_favors_clean_names(self):
        """Testa que scoring favorece nomes mais limpos"""
        score_mozao = ContactDeduplicator._score_name("Mozão ❤️")
        score_jessica = ContactDeduplicator._score_name("Jessica")
        
        # Jessica (mais limpo) deve ter score maior
        assert score_jessica > score_mozao


class TestRealWorldScenario:
    """Testa cenários reais baseados nos dados do usuário"""
    
    def test_user_data_scenario(self):
        """
        Simula os dados reais do usuário:
        - Mozão + Jessica (MESMO número 5524992567911)
        - Carol (único)
        - Leo andrade (único)
        """
        # Dados similares aos que o usuário mostrou
        contacts = [
            {
                "id": "5524992567911@s.whatsapp.net",
                "name": "Mozão ❤️",
                "is_group": False,
                "unread_count": 0,
            },
            {
                "id": "5524992567911@c.us",  # MESMO NÚMERO!
                "name": "Jessica Kaczmarkiewicz",
                "is_group": False,
                "unread_count": 0,
            },
            {
                "id": "52952953807024@lid",
                "name": "Carol",
                "is_group": False,
                "unread_count": 0,
            },
            {
                "id": "5521964577032@s.whatsapp.net",
                "name": "Leo andrade",
                "is_group": False,
                "unread_count": 0,
            },
        ]
        
        # Executar deduplicação
        result = ContactDeduplicator.deduplicate_contacts(contacts, keep_history=True)
        
        # Deve ter 3 contatos: 1 merged (Mozão+Jessica) + Carol + Leo
        assert len(result) == 3
        
        # Verificar que nomes únicos foram preservados
        result_names = [c.get("name") for c in result]
        assert "Carol" in result_names
        assert "Leo andrade" in result_names
        
        # Encontrar o contato merged
        merged_contact = None
        for c in result:
            if c.get("duplicates_merged"):
                merged_contact = c
                break
        
        assert merged_contact is not None
        assert merged_contact.get("duplicates_merged") == 1
        
        # Deve ter registrado os IDs originais
        original_ids = merged_contact.get("original_ids", [])
        assert len(original_ids) == 2
        assert "5524992567911@s.whatsapp.net" in original_ids
        assert "5524992567911@c.us" in original_ids


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
