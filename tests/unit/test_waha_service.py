"""Testes unitários para WAHAService."""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, List
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.adapters import waha_service as _ws_module
from src.infrastructure.adapters.waha_service import WAHAService


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_service():
    svc = WAHAService.__new__(WAHAService)
    svc.client = MagicMock()
    svc.client.request = AsyncMock(return_value=[])
    return svc


def _make_chat_list():
    return [
        {
            "id": "1@c.us",
            "name": "Alice",
            "timestamp": 1000,
            "unreadCount": 2,
            "pinned": True,
            "archived": False,
            "isGroup": False,
            "lastMessage": {"body": "Hi", "timestamp": 1000, "fromMe": False, "hasMedia": False, "type": "chat"},
        },
        {
            "id": "2@c.us",
            "name": "Bob",
            "timestamp": 500,
            "unreadCount": 0,
            "pinned": False,
            "archived": True,
            "isGroup": False,
            "lastMessage": None,
        },
    ]


# ── _request_with_retry ───────────────────────────────────────────────────────


class TestRequestWithRetry:
    @pytest.mark.asyncio
    async def test_should_return_on_success(self):
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"data": "ok"})

        result = await svc._request_with_retry("GET", "/api/chats", max_retries=1)
        assert result == {"data": "ok"}

    @pytest.mark.asyncio
    async def test_should_return_error_dict_on_non_retryable_status(self):
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"error": True, "status_code": 401})

        result = await svc._request_with_retry("GET", "/api/chats", max_retries=1)
        assert result["error"] is True

    @pytest.mark.asyncio
    async def test_should_retry_on_retryable_error_and_succeed(self):
        svc = _make_service()
        svc.client.request = AsyncMock(
            side_effect=[
                {"error": True, "status_code": 503},
                {"chats": []},
            ]
        )

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await svc._request_with_retry("GET", "/api/chats", max_retries=2, initial_delay=0.001)
        assert result == {"chats": []}

    @pytest.mark.asyncio
    async def test_should_raise_after_max_retries_exceeded(self):
        svc = _make_service()
        svc.client.request = AsyncMock(side_effect=Exception("connection error"))

        with patch("asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(Exception):
                await svc._request_with_retry("GET", "/api/chats", max_retries=2, initial_delay=0.001)

    @pytest.mark.asyncio
    async def test_should_handle_timeout_error(self):
        svc = _make_service()

        async def mock_request(*a, **kw):
            raise asyncio.TimeoutError()

        svc.client.request = mock_request

        with patch("asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(Exception):
                await svc._request_with_retry("GET", "/api/chats", max_retries=1, initial_delay=0.001)

    @pytest.mark.asyncio
    async def test_should_return_last_error_response_on_exhaustion(self):
        svc = _make_service()
        error_resp = {"error": True, "status_code": 503, "response": "busy"}
        svc.client.request = AsyncMock(return_value=error_resp)

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await svc._request_with_retry("GET", "/api/chats", max_retries=2, initial_delay=0.001)
        assert result["error"] is True


# ── Cache helpers ─────────────────────────────────────────────────────────────


class TestCacheHelpers:
    def test_should_return_cache_key_for_session(self):
        svc = _make_service()
        assert svc._get_cache_key("default") == "chats_default"

    def test_should_return_false_when_no_timestamp(self):
        svc = _make_service()
        _ws_module._chats_cache_timestamps.clear()
        assert svc._is_cache_valid("nonexistent") is False

    def test_should_return_true_when_within_ttl(self):
        svc = _make_service()
        session = "test_session_valid"
        key = svc._get_cache_key(session)
        _ws_module._chats_cache_timestamps[key] = time.time()
        assert svc._is_cache_valid(session) is True
        del _ws_module._chats_cache_timestamps[key]

    def test_should_return_false_when_expired(self):
        svc = _make_service()
        session = "test_session_expired"
        key = svc._get_cache_key(session)
        _ws_module._chats_cache_timestamps[key] = time.time() - (_ws_module.CHATS_CACHE_TTL + 1)
        assert svc._is_cache_valid(session) is False
        del _ws_module._chats_cache_timestamps[key]

    def test_should_set_and_get_cache(self):
        svc = _make_service()
        session = "test_set_cache"
        data = [{"id": "1@c.us"}]
        svc._set_cache_chats(session, data)
        assert svc._get_cached_chats(session) == data
        key = svc._get_cache_key(session)
        del _ws_module._chats_cache[key]
        del _ws_module._chats_cache_timestamps[key]

    def test_should_return_none_when_cache_empty(self):
        svc = _make_service()
        assert svc._get_cached_chats("empty_session_no_cache") is None


# ── _sort_chats ───────────────────────────────────────────────────────────────


class TestSortChats:
    def test_should_sort_by_timestamp_desc(self):
        svc = _make_service()
        chats = [{"timestamp": 100}, {"timestamp": 300}, {"timestamp": 200}]
        result = svc._sort_chats(chats, "timestamp", "desc")
        assert result[0]["timestamp"] == 300

    def test_should_sort_by_unread(self):
        svc = _make_service()
        chats = [{"unreadCount": 0}, {"unreadCount": 5}, {"unreadCount": 2}]
        result = svc._sort_chats(chats, "unread", "desc")
        assert result[0]["unreadCount"] == 5

    def test_should_sort_by_name(self):
        svc = _make_service()
        chats = [{"name": "Bob"}, {"name": "Alice"}, {"name": "Charlie"}]
        result = svc._sort_chats(chats, "name", "asc")
        assert result[0]["name"] == "Alice"

    def test_should_sort_by_pinned(self):
        svc = _make_service()
        chats = [{"pinned": False, "timestamp": 0}, {"pinned": True, "timestamp": 0}]
        result = svc._sort_chats(chats, "pinned", "desc")
        assert result[0]["pinned"] is True

    def test_should_sort_by_smart(self):
        svc = _make_service()
        chats = [
            {"pinned": False, "archived": True, "unreadCount": 0, "timestamp": 100},
            {"pinned": True, "archived": False, "unreadCount": 5, "timestamp": 200},
        ]
        result = svc._sort_chats(chats, "smart", "desc")
        assert result[0]["pinned"] is True

    def test_should_return_unchanged_for_unknown_sort(self):
        svc = _make_service()
        chats = [{"id": "1"}, {"id": "2"}]
        result = svc._sort_chats(chats, "unknown", "desc")
        assert len(result) == 2

    def test_should_return_on_sort_exception(self):
        svc = _make_service()
        result = svc._sort_chats(None, "timestamp", "desc")  # None causes exception
        assert result is None


# ── _sort_chats_detailed ──────────────────────────────────────────────────────


class TestSortChatsDetailed:
    def test_should_sort_by_timestamp(self):
        svc = _make_service()
        chats = [{"timestamp": 100}, {"timestamp": 300}]
        result = svc._sort_chats_detailed(chats, "timestamp", "desc")
        assert result[0]["timestamp"] == 300

    def test_should_sort_by_unread(self):
        svc = _make_service()
        chats = [{"unreadCount": 3}, {"unreadCount": 10}]
        result = svc._sort_chats_detailed(chats, "unread", "desc")
        assert result[0]["unreadCount"] == 10

    def test_should_sort_by_name(self):
        svc = _make_service()
        chats = [{"name": "Z"}, {"name": "A"}]
        result = svc._sort_chats_detailed(chats, "name", "asc")
        assert result[0]["name"] == "A"

    def test_should_sort_by_pinned(self):
        svc = _make_service()
        chats = [{"pinned": False, "timestamp": 0}, {"pinned": True, "timestamp": 0}]
        result = svc._sort_chats_detailed(chats, "pinned", "desc")
        assert result[0]["pinned"] is True

    def test_should_sort_by_smart(self):
        svc = _make_service()
        chats = [
            {"pinned": False, "archived": False, "unreadCount": 0, "timestamp": 0},
            {"pinned": True, "archived": False, "unreadCount": 5, "timestamp": 100},
        ]
        result = svc._sort_chats_detailed(chats, "smart", "desc")
        assert result[0]["pinned"] is True

    def test_should_return_unchanged_for_unknown_sort(self):
        svc = _make_service()
        chats = [{"id": "1"}, {"id": "2"}]
        result = svc._sort_chats_detailed(chats, "xyz", "asc")
        assert len(result) == 2


# ── get_chats ─────────────────────────────────────────────────────────────────


class TestGetChats:
    @pytest.mark.asyncio
    async def test_should_return_chats_from_api(self):
        svc = _make_service()
        chats = _make_chat_list()

        with patch.object(svc, "_get_cached_chats", return_value=None), \
             patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=chats), \
             patch.object(svc, "_set_cache_chats"):
            result = await svc.get_chats("default")
            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_should_return_cached_chats(self):
        svc = _make_service()
        from src.domain.entities.chat import Chat
        cached = [Chat(id="1@c.us", name="Alice")]

        with patch.object(svc, "_get_cached_chats", return_value=cached):
            result = await svc.get_chats("default")
            assert result is cached

    @pytest.mark.asyncio
    async def test_should_raise_when_noweb_store_not_enabled(self):
        svc = _make_service()
        error_resp = {
            "error": True,
            "status_code": 422,
            "response": {"message": "Enable NOWEB store"},
        }

        with patch.object(svc, "_get_cached_chats", return_value=None), \
             patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=error_resp):
            with pytest.raises(Exception, match="NOWEB"):
                await svc.get_chats("default")

    @pytest.mark.asyncio
    async def test_should_return_empty_list_when_non_list_response(self):
        svc = _make_service()

        with patch.object(svc, "_get_cached_chats", return_value=None), \
             patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value={"unexpected": True}):
            result = await svc.get_chats("default")
            assert result == []

    @pytest.mark.asyncio
    async def test_should_use_expired_cache_as_fallback_on_error(self):
        svc = _make_service()
        from src.domain.entities.chat import Chat
        expired = [Chat(id="1@c.us")]
        key = svc._get_cache_key("default")
        _ws_module._chats_cache[key] = expired

        with patch.object(svc, "_get_cached_chats", return_value=None), \
             patch.object(svc, "_request_with_retry", new_callable=AsyncMock, side_effect=Exception("error")):
            result = await svc.get_chats("default")
            assert result is expired

        del _ws_module._chats_cache[key]

    @pytest.mark.asyncio
    async def test_should_sort_chats_when_sort_by_provided(self):
        svc = _make_service()
        chats = _make_chat_list()

        with patch.object(svc, "_get_cached_chats", return_value=None), \
             patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=chats), \
             patch.object(svc, "_set_cache_chats"):
            result = await svc.get_chats("default", sort_by="timestamp", order="desc")
            assert len(result) == 2


# ── get_messages ──────────────────────────────────────────────────────────────


class TestGetMessages:
    @pytest.mark.asyncio
    async def test_should_return_messages(self):
        svc = _make_service()
        msgs = [
            {"id": "m1", "timestamp": 200, "body": "second"},
            {"id": "m2", "timestamp": 100, "body": "first"},
        ]
        svc.client.request = AsyncMock(return_value=msgs)

        result = await svc.get_messages("default", "1@c.us")
        assert result[0]["timestamp"] == 200

    @pytest.mark.asyncio
    async def test_should_return_empty_list_on_non_list_response(self):
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"msg": "not a list"})

        result = await svc.get_messages("default", "1@c.us")
        assert result == []

    @pytest.mark.asyncio
    async def test_should_raise_on_api_error(self):
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"error": "not found"})

        with pytest.raises(ValueError):
            await svc.get_messages("default", "1@c.us")

    @pytest.mark.asyncio
    async def test_should_raise_exception_on_error(self):
        svc = _make_service()
        svc.client.request = AsyncMock(side_effect=Exception("network error"))

        with pytest.raises(Exception, match="network error"):
            await svc.get_messages("default", "1@c.us")


# ── get_chats_detailed ────────────────────────────────────────────────────────


class TestGetChatsDetailed:
    @pytest.mark.asyncio
    async def test_should_return_detailed_chats(self):
        svc = _make_service()
        chats = _make_chat_list()

        with patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=chats), \
             patch.object(svc, "_set_cache_chats"):
            result = await svc.get_chats_detailed("default")
            assert len(result) == 2
            assert "id" in result[0]

    @pytest.mark.asyncio
    async def test_should_raise_on_noweb_store_error(self):
        svc = _make_service()
        error_resp = {
            "error": True,
            "status_code": 422,
            "response": {"message": "Enable NOWEB store"},
        }

        with patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=error_resp):
            with pytest.raises(Exception, match="NOWEB"):
                await svc.get_chats_detailed("default")

    @pytest.mark.asyncio
    async def test_should_return_empty_on_non_list(self):
        svc = _make_service()

        with patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value="invalid"):
            result = await svc.get_chats_detailed("default")
            assert result == []

    @pytest.mark.asyncio
    async def test_should_sort_when_sort_by_provided(self):
        svc = _make_service()
        chats = _make_chat_list()

        with patch.object(svc, "_request_with_retry", new_callable=AsyncMock, return_value=chats), \
             patch.object(svc, "_set_cache_chats"):
            result = await svc.get_chats_detailed("default", sort_by="timestamp", order="desc")
            assert len(result) == 2

    @pytest.mark.asyncio
    async def test_should_use_cached_detailed_chats(self):
        svc = _make_service()
        session = "default"
        cached_data = [{"id": "1@c.us", "name": "Cached"}]
        cache_key = f"chats_detailed_{session}_None_desc"
        _ws_module._chats_cache[cache_key] = cached_data

        key = svc._get_cache_key(session)
        _ws_module._chats_cache_timestamps[key] = time.time()

        result = await svc.get_chats_detailed(session)
        assert result is cached_data

        del _ws_module._chats_cache[cache_key]
        del _ws_module._chats_cache_timestamps[key]


# ── get_chat_picture ──────────────────────────────────────────────────────────


class TestGetChatPicture:
    @pytest.mark.asyncio
    async def test_should_return_base64_for_jpeg_image(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "image/jpeg"}
        mock_resp.content = b"\xff\xd8\xff\xe0" + b"\x00" * 100
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "picture" in result
        assert result["chatId"] == "1@c.us"

    @pytest.mark.asyncio
    async def test_should_return_base64_for_png_image(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "image/png"}
        mock_resp.content = b"\x89PNG" + b"\x00" * 100
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "picture" in result

    @pytest.mark.asyncio
    async def test_should_return_error_on_404(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_resp.headers = {}
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_return_error_on_403(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_resp.headers = {}
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert result["error"] == "Access denied"

    @pytest.mark.asyncio
    async def test_should_return_error_on_non_200(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_resp.headers = {}
        mock_resp.text = "error"
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_return_error_for_empty_content(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "image/jpeg"}
        mock_resp.content = b""
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_response_with_url(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/json"}
        mock_resp.content = b'{"url":"http://img.test/pic.jpg"}'
        mock_resp.json.return_value = {"url": "http://img.test/pic.jpg"}
        svc.client.request = AsyncMock(return_value=mock_resp)

        # Mock httpx download
        mock_img_resp = MagicMock()
        mock_img_resp.status_code = 200
        mock_img_resp.headers = {"content-type": "image/jpeg"}
        mock_img_resp.content = b"\xff\xd8\xff" + b"\x00" * 50

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_img_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await svc.get_chat_picture("default", "1@c.us")
            assert "picture" in result

    @pytest.mark.asyncio
    async def test_should_handle_exception_gracefully(self):
        svc = _make_service()
        svc.client.request = AsyncMock(side_effect=Exception("network error"))

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_force_encode_when_image_content_type_but_unknown_magic(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "image/webp"}
        mock_resp.content = b"RIFFWEBP" + b"\x00" * 50  # WEBP magic
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "picture" in result or "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_response_with_picture_key(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "application/json"}
        mock_resp.content = b'{"picture":"base64abc"}'
        mock_resp.json.return_value = {"picture": "base64abc"}
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert result.get("picture") == "base64abc"

    @pytest.mark.asyncio
    async def test_should_handle_text_content_type(self):
        svc = _make_service()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "text/plain"}
        mock_resp.content = b"not an image"
        mock_resp.text = "not an image"
        svc.client.request = AsyncMock(return_value=mock_resp)

        result = await svc.get_chat_picture("default", "1@c.us")
        assert "error" in result
