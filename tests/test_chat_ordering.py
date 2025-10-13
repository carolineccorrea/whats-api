"""
Testes para as funcionalidades de ordenação de chats
"""
import pytest
from unittest.mock import patch, MagicMock
from src.infrastructure.adapters.waha_service import WAHAService


class TestChatOrdering:
    """Testes para ordenação de chats"""

    def setup_method(self):
        """Setup para cada teste"""
        self.service = WAHAService()
        self.sample_chats = [
            {
                "id": "chat1@c.us",
                "name": "Chat A",
                "timestamp": 1000,
                "unreadCount": 5,
                "pinned": False,
                "archived": False
            },
            {
                "id": "chat2@c.us", 
                "name": "Chat B",
                "timestamp": 2000,
                "unreadCount": 0,
                "pinned": True,
                "archived": False
            },
            {
                "id": "chat3@c.us",
                "name": "Chat C", 
                "timestamp": 1500,
                "unreadCount": 3,
                "pinned": False,
                "archived": False
            }
        ]

    def test_sort_by_timestamp_desc(self):
        """Testa ordenação por timestamp decrescente"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "timestamp", "desc")
        
        # Deve ordenar do mais recente para o mais antigo
        assert sorted_chats[0]["timestamp"] == 2000  # Chat B
        assert sorted_chats[1]["timestamp"] == 1500  # Chat C  
        assert sorted_chats[2]["timestamp"] == 1000  # Chat A

    def test_sort_by_timestamp_asc(self):
        """Testa ordenação por timestamp crescente"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "timestamp", "asc")
        
        # Deve ordenar do mais antigo para o mais recente
        assert sorted_chats[0]["timestamp"] == 1000  # Chat A
        assert sorted_chats[1]["timestamp"] == 1500  # Chat C
        assert sorted_chats[2]["timestamp"] == 2000  # Chat B

    def test_sort_by_unread_desc(self):
        """Testa ordenação por mensagens não lidas (desc)"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "unread", "desc")
        
        # Deve ordenar do maior para menor número de não lidas
        assert sorted_chats[0]["unreadCount"] == 5   # Chat A
        assert sorted_chats[1]["unreadCount"] == 3   # Chat C
        assert sorted_chats[2]["unreadCount"] == 0   # Chat B

    def test_sort_by_name_asc(self):
        """Testa ordenação alfabética por nome"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "name", "asc")
        
        # Deve ordenar alfabeticamente
        assert sorted_chats[0]["name"] == "Chat A"
        assert sorted_chats[1]["name"] == "Chat B"
        assert sorted_chats[2]["name"] == "Chat C"

    def test_sort_by_pinned(self):
        """Testa ordenação por chats fixados"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "pinned", "desc")
        
        # Chat fixado deve vir primeiro
        assert sorted_chats[0]["pinned"] is True    # Chat B (fixado)
        assert sorted_chats[0]["name"] == "Chat B"

    def test_sort_smart_ordering(self):
        """Testa ordenação inteligente"""
        sorted_chats = self.service._sort_chats(self.sample_chats, "smart", "desc")
        
        # Chat fixado deve vir primeiro (Chat B)
        # Depois por não lidas e timestamp
        assert sorted_chats[0]["pinned"] is True  # Chat B (fixado)
        assert sorted_chats[0]["name"] == "Chat B"

    def test_invalid_sort_parameter(self):
        """Testa parâmetro de ordenação inválido"""
        # Deve retornar lista original se sort_by inválido
        sorted_chats = self.service._sort_chats(self.sample_chats, "invalid", "desc")
        assert len(sorted_chats) == 3
        # Deve retornar na ordem original
        assert sorted_chats == self.sample_chats

    @patch("src.infrastructure.adapters.waha_client.WAHAClient.request")
    async def test_get_chats_with_sorting(self, mock_request):
        """Testa get_chats com parâmetros de ordenação"""
        mock_request.return_value = self.sample_chats
        
        result = await self.service.get_chats("default", sort_by="timestamp", order="desc")
        
        # Verifica se a requisição foi feita
        mock_request.assert_called_once_with("GET", "/api/default/chats")
        
        # Verifica se retornou objetos Chat
        assert len(result) == 3
        assert hasattr(result[0], 'id')
        assert hasattr(result[0], 'name')

    def test_empty_chat_list_sorting(self):
        """Testa ordenação com lista vazia"""
        sorted_chats = self.service._sort_chats([], "timestamp", "desc")
        assert sorted_chats == []

    def test_single_chat_sorting(self):
        """Testa ordenação com um único chat"""
        single_chat = [self.sample_chats[0]]
        sorted_chats = self.service._sort_chats(single_chat, "timestamp", "desc")
        assert len(sorted_chats) == 1
        assert sorted_chats[0] == self.sample_chats[0]