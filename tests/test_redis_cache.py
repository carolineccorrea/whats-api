"""
Testes para MessageHistoryCache (Redis Sorted Sets)

Testa:
- Save/Get de mensagens individuais
- Bulk operations
- TTL e auto-limpeza
- Trim automático (MAX_MESSAGES_PER_CONTACT)
- Estatísticas
- Multi-tenant (company_id)
"""
import pytest
import json
import time
from unittest.mock import AsyncMock, MagicMock, patch
from src.infrastructure.cache.message_history_cache import (
    MessageHistoryCache,
    MAX_MESSAGES_PER_CONTACT,
    DEFAULT_TTL_SECONDS,
)


@pytest.fixture
def message_sample():
    """Mensagem de teste"""
    return {
        "id": "msg_123",
        "timestamp": 1234567890,
        "from": "5521999999999@c.us",
        "fromMe": False,
        "body": "Test message",
        "hasMedia": False,
        "type": "chat",
        "chatId": "5521999999999@c.us",
    }


@pytest.fixture
def messages_sample():
    """Lista de mensagens de teste"""
    messages = []
    for i in range(5):
        messages.append({
            "id": f"msg_{i}",
            "timestamp": 1234567890 + i,
            "from": "5521999999999@c.us",
            "fromMe": i % 2 == 0,
            "body": f"Test message {i}",
            "hasMedia": False,
            "type": "chat",
            "chatId": "5521999999999@c.us",
        })
    return messages


class TestMessageHistoryCache:
    """Testes do MessageHistoryCache"""

    @pytest.mark.asyncio
    async def test_cache_initialization(self):
        """Teste inicialização do cache"""
        cache = MessageHistoryCache()
        assert cache.redis_url == "redis://localhost:6380"
        assert cache._redis is None  # Lazy init
        assert cache._stats["messages_saved"] == 0

    @pytest.mark.asyncio
    async def test_make_key_generation(self):
        """Teste geração de chave Redis"""
        cache = MessageHistoryCache()
        key = cache._make_key("company_1", "chat_123")
        assert key == "msg_history:company_1:chat_123"

    @pytest.mark.asyncio
    async def test_clean_message(self, message_sample):
        """Teste limpeza de mensagem"""
        cache = MessageHistoryCache()
        clean = cache._clean_message(message_sample)

        # Validar que campos essenciais estão presentes
        assert clean["id"] == "msg_123"
        assert clean["timestamp"] == 1234567890
        assert clean["from"] == "5521999999999@c.us"
        assert clean["body"] == "Test message"
        assert clean["fromMe"] is False
        assert clean["hasMedia"] is False
        assert clean["type"] == "chat"

    @pytest.mark.asyncio
    async def test_clean_message_with_media(self):
        """Teste limpeza de mensagem com mídia"""
        cache = MessageHistoryCache()
        msg = {
            "id": "msg_456",
            "timestamp": 1234567890,
            "from": "5521999999999@c.us",
            "body": "Image message",
            "hasMedia": True,
            "media": {
                "mimetype": "image/jpeg",
                "filename": "photo.jpg",
                "error": None,
            },
            "ack": 3,
            "ackName": "READ",
        }

        clean = cache._clean_message(msg)
        assert clean["hasMedia"] is True
        assert clean["media"]["mimetype"] == "image/jpeg"
        assert clean["ack"] == 3
        assert clean["ackName"] == "READ"

    @pytest.mark.asyncio
    async def test_clean_message_handles_missing_fields(self):
        """Teste limpeza com campos faltando"""
        cache = MessageHistoryCache()
        msg = {
            "id": "msg_789",
            # Faltam vários campos
        }

        clean = cache._clean_message(msg)
        # Deve usar defaults
        assert clean["id"] == "msg_789"
        assert clean["from"] is None
        assert clean["body"] == ""
        assert clean["fromMe"] is False
        assert clean["hasMedia"] is False

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_save_message_success(self, mock_redis, message_sample):
        """Teste salvar mensagem com sucesso"""
        # Mock Redis
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.zadd = AsyncMock(return_value=1)
        mock_redis_instance.zremrangebyrank = AsyncMock(return_value=0)
        mock_redis_instance.expire = AsyncMock(return_value=1)
        mock_redis_instance.pipeline = MagicMock()
        mock_pipeline = AsyncMock()
        mock_pipeline.zadd = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.zremrangebyrank = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.expire = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.execute = AsyncMock(return_value=[1, 0, 1])
        mock_redis_instance.pipeline.return_value = mock_pipeline
        mock_redis.return_value = mock_redis_instance

        cache = MessageHistoryCache()
        result = await cache.save_message(
            company_id="company_1",
            chat_id="5521999999999@c.us",
            message=message_sample,
        )

        assert result is True
        assert cache._stats["messages_saved"] == 1
        mock_pipeline.execute.assert_called_once()

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_save_message_with_trim(self, mock_redis, message_sample):
        """Teste salvar mensagem com trim automático"""
        # Mock Redis com trim
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_pipeline = AsyncMock()
        mock_pipeline.zadd = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.zremrangebyrank = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.expire = AsyncMock(return_value=mock_pipeline)
        # Simular que foi trimado 1 mensagem
        mock_pipeline.execute = AsyncMock(return_value=[1, 1, 1])
        mock_redis_instance.pipeline.return_value = mock_pipeline
        mock_redis.return_value = mock_redis_instance

        cache = MessageHistoryCache()
        result = await cache.save_message(
            company_id="company_1",
            chat_id="5521999999999@c.us",
            message=message_sample,
        )

        assert result is True
        assert cache._stats["trims"] == 1

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_save_messages_bulk(self, mock_redis, messages_sample):
        """Teste salvar múltiplas mensagens"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_pipeline = AsyncMock()
        mock_pipeline.zadd = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.zremrangebyrank = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.expire = AsyncMock(return_value=mock_pipeline)
        mock_pipeline.execute = AsyncMock(return_value=[5, 0, 1])  # 5 adicionadas
        mock_redis_instance.pipeline.return_value = mock_pipeline
        mock_redis.return_value = mock_redis_instance

        cache = MessageHistoryCache()
        result = await cache.save_messages_bulk(
            company_id="company_1",
            chat_id="5521999999999@c.us",
            messages=messages_sample,
        )

        assert result == 5
        assert cache._stats["messages_saved"] == 5

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_get_history_cache_hit(self, mock_redis, messages_sample):
        """Teste buscar histórico com cache hit"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.exists = AsyncMock(return_value=True)
        
        # Simular mensagens armazenadas como JSON strings
        raw_messages = [
            json.dumps(cache._clean_message(msg), ensure_ascii=False)
            for msg in messages_sample
        ]
        
        cache = MessageHistoryCache()
        mock_redis_instance.zrange = AsyncMock(return_value=raw_messages)
        mock_redis_instance.expire = AsyncMock(return_value=1)

        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            result = await cache.get_history(
                company_id="company_1",
                chat_id="5521999999999@c.us",
            )

        assert result is not None
        assert len(result) == len(messages_sample)
        assert cache._stats["cache_hits"] == 1
        assert cache._stats["messages_read"] == len(messages_sample)

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_get_history_cache_miss(self, mock_redis):
        """Teste buscar histórico com cache miss"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.exists = AsyncMock(return_value=False)

        cache = MessageHistoryCache()
        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            result = await cache.get_history(
                company_id="company_1",
                chat_id="5521999999999@c.us",
            )

        assert result is None
        assert cache._stats["cache_misses"] == 1

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_get_message_count(self, mock_redis):
        """Teste contar mensagens em cache"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.zcard = AsyncMock(return_value=15)

        cache = MessageHistoryCache()
        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            count = await cache.get_message_count(
                company_id="company_1",
                chat_id="5521999999999@c.us",
            )

        assert count == 15

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_clear_contact_history(self, mock_redis):
        """Teste limpar histórico de um contato"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.delete = AsyncMock(return_value=1)

        cache = MessageHistoryCache()
        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            result = await cache.clear_contact_history(
                company_id="company_1",
                chat_id="5521999999999@c.us",
            )

        assert result is True

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_clear_company_history(self, mock_redis):
        """Teste limpar histórico de uma empresa"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.scan_iter = AsyncMock(
            return_value=AsyncMock(
                __aiter__=AsyncMock(
                    return_value=iter([
                        "msg_history:company_1:chat_1",
                        "msg_history:company_1:chat_2",
                        "msg_history:company_1:chat_3",
                    ])
                )
            )
        )
        mock_redis_instance.delete = AsyncMock(return_value=3)

        cache = MessageHistoryCache()
        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            result = await cache.clear_company_history(company_id="company_1")

        assert result == 3

    @pytest.mark.asyncio
    @patch("redis.asyncio.for_url")
    async def test_get_stats(self, mock_redis):
        """Teste obter estatísticas do cache"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.scan_iter = AsyncMock(
            return_value=AsyncMock(
                __aiter__=AsyncMock(
                    return_value=iter([
                        "msg_history:company_1:chat_1",
                        "msg_history:company_1:chat_2",
                    ])
                )
            )
        )
        mock_redis_instance.zcard = AsyncMock(return_value=25)
        mock_redis_instance.info = AsyncMock(
            return_value={"used_memory_human": "1.2M"}
        )

        cache = MessageHistoryCache()
        cache._stats = {
            "messages_saved": 50,
            "messages_read": 100,
            "cache_hits": 80,
            "cache_misses": 20,
            "trims": 5,
        }

        with patch.object(cache, "_get_redis", return_value=mock_redis_instance):
            stats = await cache.get_stats(company_id="company_1")

        assert stats["total_messages_cached"] >= 0
        assert stats["max_messages_per_contact"] == MAX_MESSAGES_PER_CONTACT
        assert stats["ttl_seconds"] == DEFAULT_TTL_SECONDS
        assert "operations" in stats

    @pytest.mark.asyncio
    @patch("redis.asyncio.from_url")
    async def test_close_connection(self, mock_redis):
        """Teste fechar conexão Redis"""
        mock_redis_instance = AsyncMock()
        mock_redis_instance.ping = AsyncMock()
        mock_redis_instance.close = AsyncMock()

        cache = MessageHistoryCache()
        cache._redis = mock_redis_instance

        await cache.close()

        assert cache._redis is None
        mock_redis_instance.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_error_handling_on_connection_failure(self):
        """Teste tratamento de erro ao falhar conexão"""
        cache = MessageHistoryCache(redis_url="redis://invalid-host:9999")

        # Tentar conectar a host inválido deve lançar exceção
        with pytest.raises(Exception):
            await cache._get_redis()

    @pytest.mark.asyncio
    async def test_save_message_returns_false_on_error(self):
        """Teste retornar False ao falhar salvar"""
        cache = MessageHistoryCache(redis_url="redis://invalid-host:9999")

        result = await cache.save_message(
            company_id="company_1",
            chat_id="5521999999999@c.us",
            message={"id": "test"},
        )

        assert result is False
