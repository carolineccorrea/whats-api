"""Testes unitários para o sistema de cache: InMemoryCache, HybridCache, CacheFactory."""

from __future__ import annotations

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.cache.cache_factory import CacheFactory, get_cache_service
from src.infrastructure.cache.hybrid_cache import HybridCache
from src.infrastructure.cache.memory_cache import InMemoryCache


# ── InMemoryCache ─────────────────────────────────────────────────────────────


class TestInMemoryCache:
    @pytest.fixture
    def cache(self):
        return InMemoryCache()

    @pytest.mark.asyncio
    async def test_should_return_none_when_key_not_found(self, cache):
        result = await cache.get("missing_key")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_value_when_key_exists(self, cache):
        await cache.set("key1", "value1", ttl=60)
        result = await cache.get("key1")
        assert result == "value1"

    @pytest.mark.asyncio
    async def test_should_return_none_when_key_expired(self, cache):
        await cache.set("key1", "value1", ttl=1)
        # Manipulate cache internals to make it appear expired
        cache._cache["key1"] = (time.time() - 1, "value1")
        result = await cache.get("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_delete_key(self, cache):
        await cache.set("key1", "value1", ttl=60)
        await cache.delete("key1")
        result = await cache.get("key1")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_delete_nonexistent_key_without_error(self, cache):
        # Should not raise
        await cache.delete("nonexistent")

    @pytest.mark.asyncio
    async def test_should_clear_all_entries(self, cache):
        await cache.set("key1", "v1", ttl=60)
        await cache.set("key2", "v2", ttl=60)
        await cache.clear()
        assert await cache.get("key1") is None
        assert await cache.get("key2") is None

    @pytest.mark.asyncio
    async def test_should_return_stats(self, cache):
        await cache.set("key1", "v1", ttl=60)
        await cache.get("key1")  # hit
        await cache.get("missing")  # miss

        stats = await cache.get_stats()
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["sets"] == 1
        assert "hit_ratio" in stats
        assert "cache_size" in stats

    @pytest.mark.asyncio
    async def test_should_return_hit_ratio_zero_when_no_requests(self, cache):
        stats = await cache.get_stats()
        assert stats["hit_ratio"] == 0

    @pytest.mark.asyncio
    async def test_should_track_delete_stats(self, cache):
        await cache.set("k", "v", 60)
        await cache.delete("k")
        stats = await cache.get_stats()
        assert stats["deletes"] == 1

    @pytest.mark.asyncio
    async def test_should_cleanup_expired_entries(self, cache):
        await cache.set("key1", "v1", ttl=60)
        await cache.set("key2", "v2", ttl=60)
        # Make key2 appear expired
        cache._cache["key2"] = (time.time() - 1, "v2")

        cleaned = await cache.cleanup_expired()
        assert cleaned == 1
        assert await cache.get("key1") == "v1"

    @pytest.mark.asyncio
    async def test_should_return_zero_cleaned_when_nothing_expired(self, cache):
        await cache.set("key1", "v1", ttl=60)
        cleaned = await cache.cleanup_expired()
        assert cleaned == 0

    @pytest.mark.asyncio
    async def test_should_set_dict_value(self, cache):
        data = {"nested": {"value": 42}}
        await cache.set("dict_key", data, ttl=60)
        result = await cache.get("dict_key")
        assert result == data

    @pytest.mark.asyncio
    async def test_should_overwrite_existing_key(self, cache):
        await cache.set("k", "first", ttl=60)
        await cache.set("k", "second", ttl=60)
        assert await cache.get("k") == "second"


# ── HybridCache ───────────────────────────────────────────────────────────────


class TestHybridCache:
    @pytest.fixture
    def memory_only_cache(self):
        return HybridCache(redis_cache=None)

    @pytest.fixture
    def mock_redis(self):
        redis = MagicMock()
        redis.get = AsyncMock(return_value=None)
        redis.set = AsyncMock(return_value=None)
        redis.delete = AsyncMock(return_value=None)
        redis.clear = AsyncMock(return_value=None)
        redis.get_stats = AsyncMock(return_value={"hits": 0})
        redis.cleanup_expired = AsyncMock(return_value=5)
        return redis

    @pytest.fixture
    def hybrid_cache(self, mock_redis):
        return HybridCache(redis_cache=mock_redis)

    @pytest.mark.asyncio
    async def test_should_return_none_when_key_not_in_either_cache(
        self, memory_only_cache
    ):
        result = await memory_only_cache.get("missing")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_l1_hit_without_redis(self, memory_only_cache):
        await memory_only_cache.set("key1", "val1", ttl=60)
        result = await memory_only_cache.get("key1")
        assert result == "val1"

    @pytest.mark.asyncio
    async def test_should_return_l2_hit_and_promote_to_l1(self, hybrid_cache, mock_redis):
        mock_redis.get = AsyncMock(return_value="redis_val")
        result = await hybrid_cache.get("key1")
        assert result == "redis_val"

    @pytest.mark.asyncio
    async def test_should_return_l1_hit_without_checking_redis(
        self, hybrid_cache, mock_redis
    ):
        await hybrid_cache.set("key1", "val1", ttl=60)
        result = await hybrid_cache.get("key1")
        assert result == "val1"
        # Redis.get should not be called since L1 hit
        mock_redis.get.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_should_set_in_both_caches(self, hybrid_cache, mock_redis):
        await hybrid_cache.set("key1", "val1", ttl=60)
        mock_redis.set.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_delete_from_both_caches(self, hybrid_cache, mock_redis):
        await hybrid_cache.set("key1", "val1", ttl=60)
        await hybrid_cache.delete("key1")
        mock_redis.delete.assert_awaited()

    @pytest.mark.asyncio
    async def test_should_clear_both_caches(self, hybrid_cache, mock_redis):
        await hybrid_cache.clear()
        mock_redis.clear.assert_awaited()

    @pytest.mark.asyncio
    async def test_should_fallback_to_memory_when_redis_fails(self, hybrid_cache, mock_redis):
        mock_redis.get = AsyncMock(side_effect=Exception("Redis down"))
        # After first failure, redis_available becomes False
        result = await hybrid_cache.get("key1")
        assert result is None
        assert hybrid_cache._redis_available is False

    @pytest.mark.asyncio
    async def test_should_get_stats(self, hybrid_cache, mock_redis):
        await hybrid_cache.set("k", "v", 60)
        await hybrid_cache.get("k")  # L1 hit
        stats = await hybrid_cache.get_stats()

        assert "hybrid_stats" in stats
        assert "l1_cache" in stats
        assert "l2_cache" in stats

    @pytest.mark.asyncio
    async def test_should_get_stats_without_redis(self, memory_only_cache):
        stats = await memory_only_cache.get_stats()
        assert "hybrid_stats" in stats
        assert stats["hybrid_stats"]["hit_ratio"] == 0

    @pytest.mark.asyncio
    async def test_should_health_check_with_redis(self, hybrid_cache, mock_redis):
        mock_redis.get = AsyncMock(return_value=None)
        health = await hybrid_cache.health_check()

        assert health["memory_cache"] is True
        assert "overall_health" in health

    @pytest.mark.asyncio
    async def test_should_health_check_without_redis(self, memory_only_cache):
        health = await memory_only_cache.health_check()
        assert health["memory_cache"] is True
        assert health["overall_health"] is True

    @pytest.mark.asyncio
    async def test_should_cleanup_expired_with_redis(self, hybrid_cache, mock_redis):
        result = await hybrid_cache.cleanup_expired()
        assert "memory_cleaned" in result
        assert "redis_cleaned" in result
        assert "total_cleaned" in result

    @pytest.mark.asyncio
    async def test_should_cleanup_expired_without_redis(self, memory_only_cache):
        result = await memory_only_cache.cleanup_expired()
        assert result["redis_cleaned"] == 0

    @pytest.mark.asyncio
    async def test_should_skip_redis_when_unavailable(self, hybrid_cache, mock_redis):
        hybrid_cache._redis_available = False
        await hybrid_cache.set("k", "v", 60)
        mock_redis.set.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_should_track_l2_hits(self, hybrid_cache, mock_redis):
        mock_redis.get = AsyncMock(return_value="redis_val")
        await hybrid_cache.get("k")
        stats = await hybrid_cache.get_stats()
        assert stats["hybrid_stats"]["l2_hits"] == 1

    @pytest.mark.asyncio
    async def test_should_track_misses(self, hybrid_cache, mock_redis):
        mock_redis.get = AsyncMock(return_value=None)
        await hybrid_cache.get("missing_key")
        stats = await hybrid_cache.get_stats()
        assert stats["hybrid_stats"]["misses"] == 1

    @pytest.mark.asyncio
    async def test_should_handle_redis_error_in_stats(self, hybrid_cache, mock_redis):
        mock_redis.get_stats = AsyncMock(side_effect=Exception("Redis error"))
        stats = await hybrid_cache.get_stats()
        assert "hybrid_stats" in stats

    @pytest.mark.asyncio
    async def test_should_handle_redis_error_in_cleanup(self, hybrid_cache, mock_redis):
        mock_redis.cleanup_expired = AsyncMock(side_effect=Exception("Redis error"))
        result = await hybrid_cache.cleanup_expired()
        assert "memory_cleaned" in result


# ── CacheFactory ──────────────────────────────────────────────────────────────


class TestCacheFactory:
    def setup_method(self):
        """Reset singleton before each test."""
        CacheFactory.reset()

    def teardown_method(self):
        """Reset singleton after each test."""
        CacheFactory.reset()

    def test_should_return_memory_cache_when_type_is_memory(self):
        cache = CacheFactory.create_cache("memory")
        assert isinstance(cache, InMemoryCache)

    def test_should_return_same_instance_when_called_twice(self):
        cache1 = CacheFactory.create_cache("memory")
        cache2 = CacheFactory.create_cache("memory")
        assert cache1 is cache2

    def test_should_raise_when_invalid_type(self):
        with pytest.raises(ValueError, match="Tipo de cache inválido"):
            CacheFactory.create_cache("invalid_type")

    def test_should_return_memory_cache_in_auto_mode_without_aioredis(self):
        with patch.dict("sys.modules", {"aioredis": None}):
            cache = CacheFactory.create_cache("auto")
            assert isinstance(cache, InMemoryCache)

    def test_should_return_none_when_no_instance(self):
        assert CacheFactory.get_instance() is None

    def test_should_return_instance_after_creation(self):
        CacheFactory.create_cache("memory")
        assert CacheFactory.get_instance() is not None

    def test_should_return_memory_cache_when_redis_import_fails(self):
        with patch("builtins.__import__", side_effect=lambda name, *args, **kwargs: (
            (_ for _ in ()).throw(ImportError("no module")) if name == "src.infrastructure.cache.redis_cache" else __import__(name, *args, **kwargs)
        )):
            CacheFactory.reset()
            cache = CacheFactory.create_cache("redis")
            assert isinstance(cache, InMemoryCache)

    def test_should_return_memory_cache_for_hybrid_when_redis_import_fails(self):
        with patch("builtins.__import__", side_effect=lambda name, *args, **kwargs: (
            (_ for _ in ()).throw(ImportError("no module")) if name == "src.infrastructure.cache.redis_cache" else __import__(name, *args, **kwargs)
        )):
            CacheFactory.reset()
            cache = CacheFactory.create_cache("hybrid")
            assert isinstance(cache, InMemoryCache)

    @patch.dict("os.environ", {"CACHE_TYPE": "memory"})
    def test_get_cache_service_should_use_env_var(self):
        cache = get_cache_service()
        assert cache is not None

    def test_should_create_memory_cache_in_auto_when_aioredis_available(self):
        """In dev (non-production), auto should return memory cache."""
        mock_aioredis = MagicMock()
        with patch.dict("sys.modules", {"aioredis": mock_aioredis}):
            with patch.dict("os.environ", {"ENVIRONMENT": "development"}):
                cache = CacheFactory.create_cache("auto")
                assert isinstance(cache, InMemoryCache)
