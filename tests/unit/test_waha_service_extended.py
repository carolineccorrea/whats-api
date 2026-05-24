"""Extended unit tests for WAHAService — covering remaining branches."""

from __future__ import annotations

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


# ── _request_with_retry — dict logging branch ─────────────────────────────────

class TestRequestWithRetryDictLogging:
    @pytest.mark.asyncio
    async def test_should_log_dict_keys_on_dict_response(self):
        """Line 57->61: dict response triggers key logging before error check."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"data": "ok"})
        result = await svc._request_with_retry("GET", "/api/chats")
        assert result == {"data": "ok"}


# ── get_chats — extra error branches ─────────────────────────────────────────

class TestGetChatsExtraErrors:
    @pytest.mark.asyncio
    async def test_should_raise_on_422_status_code_int(self):
        """Lines 186-190: 422 status triggers NOWEB store error."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 422, "response": "store not enabled"}
        )
        with pytest.raises(Exception, match="Enable NOWEB store"):
            await svc.get_chats("default")

    @pytest.mark.asyncio
    async def test_should_raise_on_422_status_code_string(self):
        """Lines 186-190: '422' string also triggers NOWEB store error."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": "422", "response": "store not enabled"}
        )
        with pytest.raises(Exception, match="Enable NOWEB store"):
            await svc.get_chats("default")

    @pytest.mark.asyncio
    async def test_should_raise_when_no_cache_and_non_noweb_error(self):
        """Lines 198-200: no cache + non-NOWEB error → raises."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 500, "response": "Internal error"}
        )
        # ensure no cache exists
        key = svc._get_cache_key("no_cache_session_xyz")
        _ws_module._chats_cache.pop(key, None)
        with pytest.raises(Exception, match="WAHA API error"):
            await svc.get_chats("no_cache_session_xyz")

    @pytest.mark.asyncio
    async def test_should_use_expired_cache_on_non_recoverable_error(self):
        """Lines 192-196: expired cache returned as fallback."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 503, "response": "Service Unavailable"}
        )
        # manually inject an expired cache entry
        key = svc._get_cache_key("cached_session")
        _ws_module._chats_cache[key] = [{"id": "fallback@c.us"}]
        try:
            result = await svc.get_chats("cached_session")
            assert result[0]["id"] == "fallback@c.us"
        finally:
            _ws_module._chats_cache.pop(key, None)

    @pytest.mark.asyncio
    async def test_should_use_string_error_data_for_message(self):
        """Line 171: error_data as string (not dict) → str(error_data)."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={
                "error": True,
                "status_code": 503,
                "response": "plain string error",  # string, not dict
            }
        )
        key = svc._get_cache_key("str_err_session")
        _ws_module._chats_cache.pop(key, None)
        with pytest.raises(Exception):
            await svc.get_chats("str_err_session")

    @pytest.mark.asyncio
    async def test_should_skip_chat_without_id_key(self):
        """Line 210->209: chat without 'id' key is skipped (False branch)."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(return_value=[
            {"name": "no_id_chat"},  # no 'id' key → skipped
            {"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
             "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}
        ])
        result = await svc.get_chats("default")
        # Only the second chat (with id) should be returned
        assert len(result) == 1
        assert result[0].id == "1@c.us"


# ── get_messages — empty sorted messages branch ───────────────────────────────

class TestGetMessagesEmptyBranch:
    @pytest.mark.asyncio
    async def test_should_return_empty_list_when_no_messages(self):
        """Line 333->338: if sorted_messages is empty, skip debug log."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value=[])
        result = await svc.get_messages("default", "abc@c.us")
        assert result == []


# ── get_chats_detailed — extra branches ──────────────────────────────────────

class TestGetChatsDetailedExtraErrors:
    @pytest.mark.asyncio
    async def test_should_use_string_error_data_in_detailed(self):
        """Line 384: string response data in get_chats_detailed."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 503, "response": "plain error"}
        )
        key = f"chats_detailed_str_session_None_desc"
        _ws_module._chats_cache.pop(key, None) if hasattr(_ws_module, "_chats_cache") else None
        with pytest.raises(Exception):
            await svc.get_chats_detailed("str_session")

    @pytest.mark.asyncio
    async def test_should_raise_on_422_in_detailed(self):
        """Lines 399-412: 422 in get_chats_detailed → NOWEB error."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 422, "response": "not enabled"}
        )
        with pytest.raises(Exception, match="Enable NOWEB store"):
            await svc.get_chats_detailed("default")

    @pytest.mark.asyncio
    async def test_should_use_expired_detailed_cache_on_error(self):
        """Lines 405-409: expired detailed cache used as fallback."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(
            return_value={"error": True, "status_code": 503, "response": "error"}
        )
        session = "cached_detailed_fallback"
        sort_by = None
        order = "desc"
        key = f"chats_detailed_{session}_{sort_by}_{order}"
        session_key = svc._get_cache_key(session)
        # Put data in cache but make it appear expired
        _ws_module._chats_cache[key] = [{"id": "1@c.us"}]
        _ws_module._chats_cache_timestamps[session_key] = 0  # epoch = expired
        try:
            result = await svc.get_chats_detailed(session, sort_by=sort_by, order=order)
            assert result[0]["id"] == "1@c.us"
        finally:
            _ws_module._chats_cache.pop(key, None)
            _ws_module._chats_cache_timestamps.pop(session_key, None)

    @pytest.mark.asyncio
    async def test_sort_chats_detailed_exception_returns_input(self):
        """Lines 508-510: sort exception returns chats_data unchanged."""
        svc = _make_service()
        # Pass None to cause exception in sort
        result = svc._sort_chats_detailed(None, "timestamp", "desc")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_handle_dict_chat_id_in_detailed(self):
        """Line 427: chat_id is a dict → uses _serialized."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(return_value=[
            {"id": {"_serialized": "5521@c.us"}, "name": "Test",
             "timestamp": 0, "unreadCount": 0, "pinned": False, "archived": False,
             "isGroup": False, "lastMessage": None}
        ])
        result = await svc.get_chats_detailed("default")
        assert any(c.get("id") == "5521@c.us" for c in result)

    @pytest.mark.asyncio
    async def test_should_skip_chat_without_id_in_detailed(self):
        """Line 424->423: chat without 'id' key is skipped in get_chats_detailed."""
        svc = _make_service()
        svc._request_with_retry = AsyncMock(return_value=[
            {"name": "no_id"},  # no 'id' key → skipped
            {"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
             "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}
        ])
        result = await svc.get_chats_detailed("default")
        assert len(result) == 1


# ── get_chat_picture — additional branches ────────────────────────────────────

class TestGetChatPictureAdditionalBranches:
    def _make_response(self, status=200, content=b"", content_type="", text=""):
        r = MagicMock()
        r.status_code = status
        r.content = content
        r.headers = {"content-type": content_type}
        r.text = text
        r.json = MagicMock(return_value={})
        return r

    @pytest.mark.asyncio
    async def test_should_handle_encoding_error_for_is_image(self):
        """Lines 584-586: base64 encoding fails for detected image."""
        svc = _make_service()
        r = self._make_response(content=b"\xff\xd8\xff" + b"x" * 10, content_type="image/jpeg")
        svc.client.request = AsyncMock(return_value=r)
        with patch("base64.b64encode", side_effect=Exception("encode error")):
            result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_image_content_type_no_magic_bytes(self):
        """Lines 589-596: Content-Type is image/ but magic bytes not matched → force encode."""
        svc = _make_service()
        r = self._make_response(content=b"UNKNOWNBYTES", content_type="image/webp")
        r.headers = {"content-type": "image/webp"}
        svc.client.request = AsyncMock(return_value=r)
        result = await svc.get_chat_picture("default", "abc@c.us")
        assert "picture" in result

    @pytest.mark.asyncio
    async def test_should_handle_image_content_type_encoding_error(self):
        """Lines 597-599: force encode fails → error."""
        svc = _make_service()
        r = self._make_response(content=b"UNKNOWNBYTES", content_type="image/webp")
        r.headers = {"content-type": "image/webp"}
        svc.client.request = AsyncMock(return_value=r)
        with patch("base64.b64encode", side_effect=Exception("encode fail")):
            result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_non_200_with_text_error(self):
        """Lines 541-542: response.text access in non-200 handler."""
        svc = _make_service()
        r = self._make_response(status=500, content=b"error content", content_type="text/plain")
        r.text = "server error"
        r.headers = {"content-type": "text/plain"}
        svc.client.request = AsyncMock(return_value=r)
        result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_url_download_non_image(self):
        """Lines 651-657: downloaded content is not an image."""
        svc = _make_service()
        r = self._make_response(status=200, content=b'{"url":"http://example.com/img.jpg"}',
                                content_type="application/json")
        r.json = MagicMock(return_value={"url": "http://example.com/img.jpg"})
        r.headers = {"content-type": "application/json"}
        svc.client.request = AsyncMock(return_value=r)

        # Mock httpx.AsyncClient to return non-image content
        mock_img_response = MagicMock()
        mock_img_response.status_code = 200
        mock_img_response.content = b"not an image"
        mock_img_response.headers = {"content-type": "text/plain"}

        mock_img_client = AsyncMock()
        mock_img_client.__aenter__ = AsyncMock(return_value=mock_img_client)
        mock_img_client.__aexit__ = AsyncMock(return_value=None)
        mock_img_client.get = AsyncMock(return_value=mock_img_response)

        with patch("httpx.AsyncClient", return_value=mock_img_client):
            result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_url_download_http_error(self):
        """Lines 658-665: download returns non-200 status."""
        svc = _make_service()
        r = self._make_response(status=200, content=b'{}', content_type="application/json")
        r.json = MagicMock(return_value={"url": "http://example.com/img.jpg"})
        r.headers = {"content-type": "application/json"}
        svc.client.request = AsyncMock(return_value=r)

        mock_img_response = MagicMock()
        mock_img_response.status_code = 403
        mock_img_client = AsyncMock()
        mock_img_client.__aenter__ = AsyncMock(return_value=mock_img_client)
        mock_img_client.__aexit__ = AsyncMock(return_value=None)
        mock_img_client.get = AsyncMock(return_value=mock_img_response)

        with patch("httpx.AsyncClient", return_value=mock_img_client):
            result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_url_download_exception(self):
        """Lines 667-672: exception during image download."""
        svc = _make_service()
        r = self._make_response(status=200, content=b'{}', content_type="application/json")
        r.json = MagicMock(return_value={"url": "http://example.com/img.jpg"})
        r.headers = {"content-type": "application/json"}
        svc.client.request = AsyncMock(return_value=r)

        mock_img_client = AsyncMock()
        mock_img_client.__aenter__ = AsyncMock(return_value=mock_img_client)
        mock_img_client.__aexit__ = AsyncMock(return_value=None)
        mock_img_client.get = AsyncMock(side_effect=Exception("Network error"))

        with patch("httpx.AsyncClient", return_value=mock_img_client):
            result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_no_url_no_picture_key(self):
        """Line 680: JSON dict with no url, no picture keys → error."""
        svc = _make_service()
        r = self._make_response(status=200, content=b'{}', content_type="application/json")
        r.json = MagicMock(return_value={"someKey": "someValue"})
        r.headers = {"content-type": "application/json"}
        svc.client.request = AsyncMock(return_value=r)
        result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_json_parsing_error(self):
        """Lines 681-683: response.json() raises exception."""
        svc = _make_service()
        r = self._make_response(status=200, content=b'bad-json', content_type="application/json")
        r.json = MagicMock(side_effect=Exception("JSON decode error"))
        r.headers = {"content-type": "application/json"}
        svc.client.request = AsyncMock(return_value=r)
        result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_text_response_read_error(self):
        """Lines 690-691: response.text raises in text branch."""
        svc = _make_service()
        r = self._make_response(status=200, content=b"some text", content_type="text/plain")
        r.headers = {"content-type": "text/plain"}
        # Make response.text raise exception
        type(r).text = property(fget=lambda self: (_ for _ in ()).throw(Exception("text error")))
        svc.client.request = AsyncMock(return_value=r)
        result = await svc.get_chat_picture("default", "abc@c.us")
        assert "error" in result


# ── get_contact ───────────────────────────────────────────────────────────────

class TestGetContact:
    @pytest.mark.asyncio
    async def test_should_return_contact_on_success(self):
        """Lines 715-727: successful contact lookup."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"id": "abc@c.us", "name": "Alice"})
        result = await svc.get_contact("default", "abc@c.us")
        assert result["name"] == "Alice"

    @pytest.mark.asyncio
    async def test_should_return_empty_dict_on_error(self):
        """Lines 729-732: error response → {}."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"error": True, "message": "not found"})
        result = await svc.get_contact("default", "abc@c.us")
        assert result == {}

    @pytest.mark.asyncio
    async def test_should_return_empty_dict_on_exception(self):
        """Lines 734-736: exception → {}."""
        svc = _make_service()
        svc.client.request = AsyncMock(side_effect=Exception("connection error"))
        result = await svc.get_contact("default", "abc@c.us")
        assert result == {}

    @pytest.mark.asyncio
    async def test_should_pass_contact_id_in_params(self):
        """send_message line 739: delegates to client.request."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"id": "abc@c.us"})
        await svc.get_contact("default", "abc@c.us")
        svc.client.request.assert_called_once_with(
            "GET", "/api/contacts", params={"session": "default", "contactId": "abc@c.us"}
        )


# ── send_message ──────────────────────────────────────────────────────────────

class TestSendMessage:
    @pytest.mark.asyncio
    async def test_should_call_send_text_endpoint(self):
        """Line 739: send_message delegates to client.request."""
        svc = _make_service()
        svc.client.request = AsyncMock(return_value={"id": "msg1"})
        result = await svc.send_message("default", "abc@c.us", "Hello!")
        assert result == {"id": "msg1"}
        svc.client.request.assert_called_once_with(
            "POST", "/api/sendText", {"chatId": "abc@c.us", "text": "Hello!", "session": "default"}
        )


# ── get_chats_with_messages ───────────────────────────────────────────────────

class TestGetChatsWithMessages:
    @pytest.mark.asyncio
    async def test_should_return_chats_with_messages(self):
        """Lines 775-929: basic happy path of get_chats_with_messages."""
        svc = _make_service()

        mock_chats = [
            {"id": "1@c.us", "name": "Alice", "timestamp": 1000, "unreadCount": 0,
             "pinned": False, "archived": False, "isGroup": False, "lastMessage": None},
            {"id": "2@c.us", "name": "Bob", "timestamp": 500, "unreadCount": 0,
             "pinned": False, "archived": False, "isGroup": False, "lastMessage": None},
        ]
        mock_messages = [
            {"id": "m1", "timestamp": 900, "fromMe": False, "body": "Hi", "from": "1@c.us"}
        ]

        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(return_value=mock_messages)

        result = await svc.get_chats_with_messages("default", page=0, page_size=2)
        assert result["status"] == "success"
        assert "data" in result
        assert result["pagination"]["total_chats"] == 2

    @pytest.mark.asyncio
    async def test_should_paginate_correctly(self):
        """Lines 784-790: pagination slicing."""
        svc = _make_service()
        mock_chats = [
            {"id": f"{i}@c.us", "name": f"Chat{i}", "timestamp": i, "unreadCount": 0,
             "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}
            for i in range(5)
        ]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(return_value=[])

        result = await svc.get_chats_with_messages("default", page=1, page_size=2)
        assert result["pagination"]["has_next"] is True
        assert len(result["data"]) == 2

    @pytest.mark.asyncio
    async def test_should_handle_message_fetch_error(self):
        """Lines 833-837: exception per chat returns empty messages."""
        svc = _make_service()
        mock_chats = [{"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
                       "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(side_effect=Exception("timeout"))

        result = await svc.get_chats_with_messages("default")
        assert result["data"][0]["lastMessages"] == []

    @pytest.mark.asyncio
    async def test_should_handle_message_error_response(self):
        """Lines 804-808: messages response is error dict → return []."""
        svc = _make_service()
        mock_chats = [{"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
                       "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(return_value={"error": True, "response": "bad"})

        result = await svc.get_chats_with_messages("default")
        assert result["data"][0]["lastMessages"] == []

    @pytest.mark.asyncio
    async def test_should_handle_non_list_message_response(self):
        """Lines 810-814: messages response is unexpected type → return []."""
        svc = _make_service()
        mock_chats = [{"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
                       "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(return_value="not a list")

        result = await svc.get_chats_with_messages("default")
        assert result["data"][0]["lastMessages"] == []

    @pytest.mark.asyncio
    async def test_should_sort_messages_by_timestamp_desc(self):
        """Lines 818-826: messages sorted descending by timestamp."""
        svc = _make_service()
        mock_chats = [{"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
                       "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}]
        msgs = [
            {"id": "a", "timestamp": 100, "fromMe": False, "body": "A"},
            {"id": "b", "timestamp": 300, "fromMe": False, "body": "B"},
            {"id": "c", "timestamp": 200, "fromMe": False, "body": "C"},
        ]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(return_value=msgs)

        result = await svc.get_chats_with_messages("default", message_count=10)
        first_msg = result["data"][0]["lastMessages"][0]
        assert first_msg["timestamp"] == 300  # highest first

    @pytest.mark.asyncio
    async def test_should_handle_exception_in_gather(self):
        """Lines 846-852: exception in asyncio.gather is handled via return_exceptions."""
        svc = _make_service()
        mock_chats = [{"id": "1@c.us", "name": "Alice", "timestamp": 0, "unreadCount": 0,
                       "pinned": False, "archived": False, "isGroup": False, "lastMessage": None}]
        svc.get_chats_detailed = AsyncMock(return_value=mock_chats)
        svc._request_with_retry = AsyncMock(side_effect=Exception("gather failure"))

        result = await svc.get_chats_with_messages("default")
        # gather with return_exceptions=True returns Exception objects → messages=[]
        assert result["data"][0]["lastMessages"] == []

    @pytest.mark.asyncio
    async def test_should_return_error_on_get_chats_detailed_exception(self):
        """Lines 872-929: outer exception returns error status dict."""
        svc = _make_service()
        svc.get_chats_detailed = AsyncMock(side_effect=Exception("WAHA unavailable"))
        result = await svc.get_chats_with_messages("default")
        assert result["status"] == "error"
        assert "error" in result

    @pytest.mark.asyncio
    async def test_should_handle_noweb_error_in_outer_exception(self):
        """Lines 882-898: outer exception with Enable NOWEB store."""
        svc = _make_service()
        svc.get_chats_detailed = AsyncMock(side_effect=Exception("Enable NOWEB store: disabled"))
        result = await svc.get_chats_with_messages("default")
        assert result["status"] == "error"
        assert result["error_type"] == "store_not_enabled"

    @pytest.mark.asyncio
    async def test_should_handle_timeout_error_in_outer_exception(self):
        """Line 903-905: Timeout in outer exception."""
        svc = _make_service()
        svc.get_chats_detailed = AsyncMock(side_effect=Exception("Timeout connecting"))
        result = await svc.get_chats_with_messages("default")
        assert result["error_type"] == "timeout"

    @pytest.mark.asyncio
    async def test_should_handle_connection_error_in_outer_exception(self):
        """Lines 906-908: Connection error in outer exception."""
        svc = _make_service()
        svc.get_chats_detailed = AsyncMock(side_effect=Exception("Connection refused"))
        result = await svc.get_chats_with_messages("default")
        assert result["error_type"] == "connection_error"
