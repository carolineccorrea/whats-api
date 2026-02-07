"""
Testes para UpstashMessageCacheRepository
"""
import pytest
import json
from unittest.mock import AsyncMock
from src.infrastructure.repositories.message_cache_repository import (
    UpstashMessageCacheRepository,
)


class TestUpstashMessageCacheRepository:
    """Testes do repositório de cache de mensagens"""

    def test_initialization(self):
        """Teste inicialização básica do repositório"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        assert repo.rest_url == "https://test.upstash.io"
        assert repo._stats["messages_saved"] == 0

    def test_make_key(self):
        """Teste geração de chave Redis"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        key = repo._make_key("company1", "chat1")
        assert key == "msg_history:company1:chat1"

    def test_clean_message_basic(self):
        """Teste limpeza básica de mensagem"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        message = {
            "id": "msg123",
            "body": "Hello",
            "from": "user@example.com",
            "timestamp": 1234567890,
            "fromMe": True,
            "hasMedia": False
        }
        clean = repo._clean_message(message)
        assert clean["id"] == "msg123"
        assert clean["body"] == "Hello"
        assert clean["fromMe"] == True

    def test_clean_message_fallback_id(self):
        """Teste limpeza com fallback para messageId"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        message = {
            "messageId": "msg456",
            "body": "Test"
        }
        clean = repo._clean_message(message)
        assert clean["id"] == "msg456"

    @pytest.mark.asyncio
    async def test_save_message_without_redis(self):
        """Teste save sem Redis inicializado"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        result = await repo.save_message("company1", "chat1", {"body": "test"})
        assert result == False

    @pytest.mark.asyncio
    async def test_get_history_without_redis(self):
        """Teste get_history sem Redis inicializado"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        result = await repo.get_history("company1", "chat1")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_message_count_without_redis(self):
        """Teste get_message_count sem Redis"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        count = await repo.get_message_count("company1", "chat1")
        assert count == 0

    @pytest.mark.asyncio
    async def test_get_stats_without_redis(self):
        """Teste get_stats sem Redis"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        stats = await repo.get_stats()
        assert "error" in stats
        assert stats["error"] == "Upstash not available"

    @pytest.mark.asyncio
    async def test_clear_contact_history_without_redis(self):
        """Teste clear_contact_history sem Redis"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        result = await repo.clear_contact_history("company1", "chat1")
        assert result == False

    @pytest.mark.asyncio
    async def test_clear_company_history_without_redis(self):
        """Teste clear_company_history sem Redis"""
        repo = UpstashMessageCacheRepository(
            rest_url="https://test.upstash.io",
            rest_token="test_token"
        )
        repo._initialized = False
        count = await repo.clear_company_history("company1")
        assert count == 0
