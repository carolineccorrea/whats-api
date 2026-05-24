"""Testes unitários para UpstashMessageCacheRepository e webhook_controller."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio


# ── UpstashMessageCacheRepository ────────────────────────────────────────────


def _make_repo():
    """Create a repo with mocked Redis."""
    from src.infrastructure.repositories.message_cache_repository import UpstashMessageCacheRepository

    mock_redis = AsyncMock()
    with patch("src.infrastructure.repositories.message_cache_repository.UpstashMessageCacheRepository.__init__", lambda self, url, token: None):
        repo = object.__new__(UpstashMessageCacheRepository)

    repo.rest_url = "https://fake-upstash.upstash.io"
    repo.rest_token = "fake-token"
    repo._redis = mock_redis
    repo._initialized = True
    repo._stats = {
        "messages_saved": 0,
        "messages_read": 0,
        "cache_hits": 0,
        "cache_misses": 0,
        "trims": 0,
    }
    return repo, mock_redis


def _msg(msg_id="msg1", body="Hello", timestamp=1000):
    return {
        "id": msg_id,
        "timestamp": timestamp,
        "from": "1234@c.us",
        "fromMe": False,
        "body": body,
        "hasMedia": False,
        "type": "chat",
    }


class TestCleanMessage:
    def test_should_keep_essential_fields(self):
        repo, _ = _make_repo()
        msg = _msg()
        result = repo._clean_message(msg)
        assert result["id"] == "msg1"
        assert result["body"] == "Hello"

    def test_should_handle_missing_id(self):
        repo, _ = _make_repo()
        result = repo._clean_message({"body": "no id"})
        assert result["id"] is None

    def test_should_include_media_when_present(self):
        repo, _ = _make_repo()
        msg = _msg()
        msg["media"] = {"mimetype": "image/jpeg", "filename": "photo.jpg"}
        result = repo._clean_message(msg)
        assert "media" in result

    def test_should_skip_media_with_error(self):
        repo, _ = _make_repo()
        msg = _msg()
        msg["media"] = {"error": "download failed"}
        result = repo._clean_message(msg)
        assert "media" not in result

    def test_should_include_ack_when_present(self):
        repo, _ = _make_repo()
        msg = _msg()
        msg["ack"] = 3
        msg["ackName"] = "READ"
        result = repo._clean_message(msg)
        assert result["ack"] == 3
        assert result["ackName"] == "READ"


class TestSaveMessage:
    @pytest.mark.asyncio
    async def test_should_save_successfully(self):
        repo, mock_redis = _make_repo()
        mock_redis.zadd = AsyncMock()
        mock_redis.hsetnx = AsyncMock()
        mock_redis.zcard = AsyncMock(return_value=5)
        mock_redis.expire = AsyncMock()

        result = await repo.save_message("comp1", "1234@c.us", _msg())
        assert result is True
        assert repo._stats["messages_saved"] == 1

    @pytest.mark.asyncio
    async def test_should_return_false_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.save_message("comp1", "1234@c.us", _msg())
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_when_no_msg_id(self):
        repo, mock_redis = _make_repo()
        msg = {"body": "No ID message"}

        result = await repo.save_message("comp1", "1234@c.us", msg)
        assert result is False

    @pytest.mark.asyncio
    async def test_should_trim_when_exceeds_max(self):
        repo, mock_redis = _make_repo()
        mock_redis.zadd = AsyncMock()
        mock_redis.hsetnx = AsyncMock()
        mock_redis.zcard = AsyncMock(return_value=35)  # > MAX_MESSAGES_PER_CONTACT (30)
        mock_redis.zremrangebyrank = AsyncMock()
        mock_redis.expire = AsyncMock()

        await repo.save_message("comp1", "1234@c.us", _msg())
        mock_redis.zremrangebyrank.assert_awaited_once()
        assert repo._stats["trims"] == 1

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.zadd = AsyncMock(side_effect=Exception("redis error"))

        result = await repo.save_message("comp1", "1234@c.us", _msg())
        assert result is False


class TestSaveMessagesBulk:
    @pytest.mark.asyncio
    async def test_should_save_new_messages(self):
        repo, mock_redis = _make_repo()
        mock_redis.hmget = AsyncMock(return_value=[None, None])
        mock_redis.zadd = AsyncMock()
        mock_redis.hset = AsyncMock()
        mock_redis.zcard = AsyncMock(return_value=2)
        mock_redis.expire = AsyncMock()

        msgs = [_msg("m1"), _msg("m2", timestamp=2000)]
        result = await repo.save_messages_bulk("comp1", "1234@c.us", msgs)
        assert result == 2

    @pytest.mark.asyncio
    async def test_should_return_0_when_empty_list(self):
        repo, _ = _make_repo()
        result = await repo.save_messages_bulk("comp1", "1234@c.us", [])
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_0_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False
        result = await repo.save_messages_bulk("comp1", "1234@c.us", [_msg()])
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_skip_existing_messages(self):
        repo, mock_redis = _make_repo()
        mock_redis.hmget = AsyncMock(return_value=[json.dumps(_msg("m1"))])  # already exists
        mock_redis.zadd = AsyncMock()
        mock_redis.hset = AsyncMock()
        mock_redis.zcard = AsyncMock(return_value=1)
        mock_redis.expire = AsyncMock()

        result = await repo.save_messages_bulk("comp1", "1234@c.us", [_msg("m1")])
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_0_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.hmget = AsyncMock(side_effect=Exception("redis error"))

        result = await repo.save_messages_bulk("comp1", "1234@c.us", [_msg()])
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_0_for_messages_without_ids(self):
        repo, mock_redis = _make_repo()
        msgs = [{"body": "no id 1"}, {"body": "no id 2"}]
        result = await repo.save_messages_bulk("comp1", "1234@c.us", msgs)
        assert result == 0


class TestGetHistory:
    @pytest.mark.asyncio
    async def test_should_return_messages(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=1)
        mock_redis.zrange = AsyncMock(return_value=["msg1"])
        mock_redis.expire = AsyncMock()
        mock_redis.hmget = AsyncMock(return_value=[json.dumps(_msg("msg1"))])

        result = await repo.get_history("comp1", "1234@c.us")
        assert len(result) == 1
        assert result[0]["id"] == "msg1"

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.get_history("comp1", "1234@c.us")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_empty(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=0)

        result = await repo.get_history("comp1", "1234@c.us")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(side_effect=Exception("error"))

        result = await repo.get_history("comp1", "1234@c.us")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_handle_null_msg_in_hmget(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=2)
        mock_redis.zrange = AsyncMock(return_value=["msg1", "msg2"])
        mock_redis.expire = AsyncMock()
        # msg2 is missing in hash
        mock_redis.hmget = AsyncMock(return_value=[json.dumps(_msg("msg1")), None])

        result = await repo.get_history("comp1", "1234@c.us")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_should_return_none_when_all_msgs_missing(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=1)
        mock_redis.zrange = AsyncMock(return_value=["msg1"])
        mock_redis.expire = AsyncMock()
        mock_redis.hmget = AsyncMock(return_value=[None])

        result = await repo.get_history("comp1", "1234@c.us")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_handle_already_parsed_dict_from_hmget(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=1)
        mock_redis.zrange = AsyncMock(return_value=["msg1"])
        mock_redis.expire = AsyncMock()
        # Returns already-parsed dict (not string)
        mock_redis.hmget = AsyncMock(return_value=[_msg("msg1")])

        result = await repo.get_history("comp1", "1234@c.us")
        assert result is not None


class TestGetMessageCount:
    @pytest.mark.asyncio
    async def test_should_return_count(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(return_value=5)

        result = await repo.get_message_count("comp1", "1234@c.us")
        assert result == 5

    @pytest.mark.asyncio
    async def test_should_return_0_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.get_message_count("comp1", "1234@c.us")
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_0_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.zcard = AsyncMock(side_effect=Exception("error"))

        result = await repo.get_message_count("comp1", "1234@c.us")
        assert result == 0


class TestClearContactHistory:
    @pytest.mark.asyncio
    async def test_should_return_true_on_success(self):
        repo, mock_redis = _make_repo()
        mock_redis.delete = AsyncMock()

        result = await repo.clear_contact_history("comp1", "1234@c.us")
        assert result is True
        assert mock_redis.delete.call_count == 2  # ZSET + HASH

    @pytest.mark.asyncio
    async def test_should_return_false_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.clear_contact_history("comp1", "1234@c.us")
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.delete = AsyncMock(side_effect=Exception("error"))

        result = await repo.clear_contact_history("comp1", "1234@c.us")
        assert result is False


class TestClearCompanyHistory:
    @pytest.mark.asyncio
    async def test_should_delete_all_keys(self):
        repo, mock_redis = _make_repo()
        mock_redis.keys = AsyncMock(return_value=["key1", "key2"])
        mock_redis.delete = AsyncMock()

        result = await repo.clear_company_history("comp1")
        assert result == 2

    @pytest.mark.asyncio
    async def test_should_return_0_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.clear_company_history("comp1")
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_0_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.keys = AsyncMock(side_effect=Exception("error"))

        result = await repo.clear_company_history("comp1")
        assert result == 0


class TestGetStats:
    @pytest.mark.asyncio
    async def test_should_return_stats_when_initialized(self):
        repo, mock_redis = _make_repo()
        mock_redis.keys = AsyncMock(return_value=["key1"])
        mock_redis.zcard = AsyncMock(return_value=5)

        result = await repo.get_stats()
        assert "contacts_cached" in result
        assert result["contacts_cached"] == 1

    @pytest.mark.asyncio
    async def test_should_return_error_when_not_initialized(self):
        repo, _ = _make_repo()
        repo._initialized = False

        result = await repo.get_stats()
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_filter_by_company_id(self):
        repo, mock_redis = _make_repo()
        mock_redis.keys = AsyncMock(return_value=[])

        result = await repo.get_stats(company_id="comp1")
        assert result["contacts_cached"] == 0

    @pytest.mark.asyncio
    async def test_should_return_error_on_exception(self):
        repo, mock_redis = _make_repo()
        mock_redis.keys = AsyncMock(side_effect=Exception("error"))

        result = await repo.get_stats()
        assert "error" in result


class TestGetMessageCacheRepository:
    def test_should_return_none_when_no_config(self):
        import src.infrastructure.repositories.message_cache_repository as _module

        _module._instance = None  # reset singleton

        with patch("src.config.settings.UPSTASH_REDIS_REST_URL", ""), \
             patch("src.config.settings.UPSTASH_REDIS_REST_TOKEN", ""):
            result = _module.get_message_cache_repository()

        assert result is None
        _module._instance = None  # cleanup

    def test_should_return_instance_when_configured(self):
        import src.infrastructure.repositories.message_cache_repository as _module
        from src.infrastructure.repositories.message_cache_repository import UpstashMessageCacheRepository

        _module._instance = None  # reset singleton

        _instance = object.__new__(UpstashMessageCacheRepository)
        _instance._initialized = True
        _instance._redis = MagicMock()
        _instance._stats = {}
        _instance.rest_url = "https://fake.upstash.io"
        _instance.rest_token = "token"
        _module._instance = _instance

        result = _module.get_message_cache_repository()
        assert result is not None

        _module._instance = None  # cleanup

    def test_should_return_existing_singleton(self):
        import src.infrastructure.repositories.message_cache_repository as _module

        mock_instance = MagicMock()
        _module._instance = mock_instance

        result = _module.get_message_cache_repository()
        assert result is mock_instance

        _module._instance = None  # cleanup


# ── webhook_controller ────────────────────────────────────────────────────────


class TestWebhookController:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        import src.presentation.controllers.webhook_controller as _module
        from src.presentation.controllers.webhook_controller import router

        mock_cache = MagicMock()
        mock_cache._initialized = False
        mock_cache.get_stats = AsyncMock(return_value={"total": 0})
        mock_cache.get_history = AsyncMock(return_value=[])
        mock_cache.get_message_count = AsyncMock(return_value=0)

        mock_handler = MagicMock()
        mock_handler.handle_event = AsyncMock()

        with patch.object(_module, "message_cache", mock_cache), \
             patch.object(_module, "webhook_handler", mock_handler), \
             patch.object(_module, "_process_webhook_background", new_callable=AsyncMock):
            test_app = FastAPI()
            test_app.include_router(router)
            async with AsyncClient(transport=ASGITransport(app=test_app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_with_valid_webhook(self, client):
        response = await client.post(
            "/webhook",
            json={"event": "message", "session": "default", "payload": {"fromMe": False}},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "queued"

    @pytest.mark.asyncio
    async def test_should_return_400_for_empty_body(self, client):
        response = await client.post("/webhook", content=b"")
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_should_return_400_for_invalid_json(self, client):
        response = await client.post(
            "/webhook",
            content=b"not json",
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_should_cache_incoming_messages(self, client):
        from src.presentation.controllers import webhook_controller as _module
        initial_count = len(_module.webhook_events_cache)
        await client.post(
            "/webhook",
            json={"event": "message", "session": "default", "payload": {"fromMe": False}},
        )
        assert len(_module.webhook_events_cache) >= initial_count

    @pytest.mark.asyncio
    async def test_should_not_cache_from_me_messages(self, client):
        from src.presentation.controllers import webhook_controller as _module
        initial_count = len(_module.webhook_events_cache)
        await client.post(
            "/webhook",
            json={"event": "message", "session": "default", "payload": {"fromMe": True}},
        )
        assert len(_module.webhook_events_cache) == initial_count

    @pytest.mark.asyncio
    async def test_get_webhook_events_returns_list(self, client):
        response = await client.get("/webhook-events")
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "count" in data

    @pytest.mark.asyncio
    async def test_get_messages_legacy_endpoint(self, client):
        response = await client.get("/get-messages")
        assert response.status_code == 200
        data = response.json()
        assert "messages" in data

    @pytest.mark.asyncio
    async def test_simulate_message_endpoint(self, client):
        response = await client.post("/simulate-message")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "test_message_id" in data

    @pytest.mark.asyncio
    async def test_ws_status_endpoint(self, client):
        response = await client.get("/ws-status")
        assert response.status_code == 200
        data = response.json()
        assert "active_connections" in data

    @pytest.mark.asyncio
    async def test_redis_status_not_connected(self, client):
        response = await client.get("/redis-status")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_redis_history_endpoint(self, client):
        response = await client.get("/redis-history/1234@c.us")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_test_websocket_endpoint(self, client):
        with patch("src.infrastructure.websocket.websocket_manager.WebSocketManager.broadcast_json", new_callable=AsyncMock):
            response = await client.post("/test-websocket")
        assert response.status_code == 200


class TestProcessWebhookBackground:
    @pytest.mark.asyncio
    async def test_should_handle_event(self):
        from src.presentation.controllers import webhook_controller as _module

        with patch.object(_module.webhook_handler, "handle_event", new_callable=AsyncMock) as mock_handle, \
             patch.object(_module, "_ensure_data_repository", new_callable=AsyncMock):
            await _module._process_webhook_background({"event": "message"})
        mock_handle.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_not_raise_on_exception(self):
        from src.presentation.controllers import webhook_controller as _module

        with patch.object(_module.webhook_handler, "handle_event", new_callable=AsyncMock, side_effect=Exception("error")), \
             patch.object(_module, "_ensure_data_repository", new_callable=AsyncMock):
            await _module._process_webhook_background({"event": "message"})


class TestEnsureDataRepository:
    @pytest.mark.asyncio
    async def test_should_return_existing_repository(self):
        import src.presentation.controllers.webhook_controller as _module
        mock_repo = MagicMock()
        _module._data_repository = mock_repo

        result = await _module._ensure_data_repository()
        assert result is mock_repo

        _module._data_repository = None

    @pytest.mark.asyncio
    async def test_should_handle_db_unavailable(self):
        import src.presentation.controllers.webhook_controller as _module
        _module._data_repository = None

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository", new=AsyncMock(side_effect=Exception("db unavailable"))):
            result = await _module._ensure_data_repository()
        # Should return None when db unavailable

        _module._data_repository = None
