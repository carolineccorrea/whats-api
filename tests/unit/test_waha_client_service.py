"""Testes unitários para WAHAClient e WAHAMessageService."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.adapters.waha_client import WAHAClient
from src.infrastructure.adapters.waha_message_service import WAHAMessageService


# ── WAHAClient ────────────────────────────────────────────────────────────────


def _make_json_response(data: dict, status_code: int = 200):
    """Create a mock httpx response with JSON content."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = data
    resp.content = b'{"ok": true}'
    resp.text = '{"ok": true}'
    resp.headers = {"content-type": "application/json"}
    return resp


def _make_error_response(status_code: int = 500, error_data=None):
    resp = MagicMock()
    resp.status_code = status_code
    if error_data:
        resp.json.return_value = error_data
    else:
        resp.json.side_effect = Exception("no json")
    resp.text = str(error_data or "error")
    resp.content = b"error"
    resp.headers = {"content-type": "text/plain"}
    return resp


class TestWAHAClient:
    @pytest.fixture
    def client(self):
        with patch("src.infrastructure.adapters.waha_client.settings") as mock_settings:
            mock_settings.WAHA_BASE_URL = "http://waha.test"
            mock_settings.WAHA_API_KEY = "test-key"
            return WAHAClient()

    @pytest.mark.asyncio
    async def test_should_return_json_on_successful_get(self, client):
        resp = _make_json_response({"chats": []})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/chats")
            assert isinstance(result, (dict, list))

    @pytest.mark.asyncio
    async def test_should_add_session_to_get_params(self, client):
        resp = _make_json_response({})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.request("GET", "/api/chats")
            call_args = mock_http.get.call_args
            assert call_args[1]["params"]["session"] == "default"

    @pytest.mark.asyncio
    async def test_should_not_add_session_to_sessions_endpoint(self, client):
        resp = _make_json_response([])
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.request("GET", "/api/sessions")
            call_args = mock_http.get.call_args
            params = call_args[1]["params"]
            assert "session" not in params

    @pytest.mark.asyncio
    async def test_should_return_error_dict_on_http_error_status(self, client):
        resp = _make_error_response(400, {"message": "bad request"})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/bad")
            assert result.get("error") is True
            assert result["status_code"] == 400

    @pytest.mark.asyncio
    async def test_should_return_error_dict_on_request_error(self, client):
        import httpx as _httpx

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(
                side_effect=_httpx.RequestError("connection refused", request=MagicMock())
            )
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/chats")
            assert result.get("error") is True
            assert result["status_code"] == 502

    @pytest.mark.asyncio
    async def test_should_return_error_dict_on_general_exception(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(side_effect=Exception("unexpected"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/chats")
            assert result.get("error") is True
            assert result["status_code"] == 500

    @pytest.mark.asyncio
    async def test_should_handle_post_request(self, client):
        resp = _make_json_response({"id": "msg1"})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("POST", "/api/sendText", {"chatId": "1@c.us", "text": "hi"})
            assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_should_return_unsupported_method_error(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("PATCH", "/api/chats")
            assert result["error"] is True
            assert result["status_code"] == 405

    @pytest.mark.asyncio
    async def test_should_handle_image_content_type(self, client):
        resp = MagicMock()
        resp.status_code = 200
        resp.headers = {"content-type": "image/jpeg"}
        resp.content = b"\xff\xd8\xff"  # JPEG magic bytes
        resp.text = "binary"

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/default/contact/picture")
            assert "data" in result

    @pytest.mark.asyncio
    async def test_should_handle_text_content_type(self, client):
        resp = MagicMock()
        resp.status_code = 200
        resp.headers = {"content-type": "text/plain"}
        resp.text = "plain text response"
        resp.content = b"plain text response"

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/ping")
            assert result == "plain text response"

    @pytest.mark.asyncio
    async def test_should_return_raw_response_when_requested(self, client):
        resp = MagicMock()
        resp.status_code = 200
        resp.headers = {"content-type": "application/json"}
        resp.json.return_value = {}

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/chats", raw_response=True)
            assert result is resp

    @pytest.mark.asyncio
    async def test_should_handle_put_request(self, client):
        resp = _make_json_response({"updated": True})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.put = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("PUT", "/api/sessions/default", {"key": "val"})
            assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_should_handle_delete_request(self, client):
        resp = MagicMock()
        resp.status_code = 204
        resp.headers = {"content-type": "application/json"}
        resp.json.return_value = {}
        resp.text = ""
        resp.content = b""

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.delete = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.request("DELETE", "/api/sessions/default")

    @pytest.mark.asyncio
    async def test_should_add_session_to_post_data(self, client):
        resp = _make_json_response({})
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.request("POST", "/api/sendText", {"chatId": "1@c.us"})
            call_args = mock_http.post.call_args
            json_data = call_args[1]["json"]
            assert json_data["session"] == "default"

    @pytest.mark.asyncio
    async def test_should_handle_error_status_without_json(self, client):
        resp = MagicMock()
        resp.status_code = 500
        resp.json.side_effect = Exception("no json")
        resp.text = "Internal Error"
        resp.headers = {"content-type": "text/plain"}
        resp.content = b"Internal Error"

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.request("GET", "/api/bad")
            assert result["error"] is True

    @pytest.mark.asyncio
    async def test_should_use_picture_timeout_for_picture_endpoint(self, client):
        resp = MagicMock()
        resp.status_code = 200
        resp.headers = {"content-type": "application/json"}
        resp.json.return_value = {}
        resp.content = b"{}"
        resp.text = "{}"

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await client.request("GET", "/api/default/contact/picture")


# ── WAHAMessageService ────────────────────────────────────────────────────────


class TestWAHAMessageService:
    @pytest.fixture
    def mock_client(self):
        client = MagicMock()
        client.request = AsyncMock(return_value={"id": "msg1"})
        return client

    @pytest.fixture
    def service(self, mock_client):
        svc = WAHAMessageService.__new__(WAHAMessageService)
        svc.client = mock_client
        return svc

    @pytest.mark.asyncio
    async def test_should_send_text(self, service, mock_client):
        result = await service.send_text("s1", "c1@c.us", "Hello")
        mock_client.request.assert_awaited_once_with(
            "POST", "/api/sendText",
            {"chatId": "c1@c.us", "text": "Hello", "session": "s1"}
        )
        assert result == {"id": "msg1"}

    @pytest.mark.asyncio
    async def test_should_send_image(self, service, mock_client):
        await service.send_image("s1", "c1@c.us", {"url": "http://img.jpg"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendImage"

    @pytest.mark.asyncio
    async def test_should_send_file(self, service, mock_client):
        await service.send_file("s1", "c1@c.us", {"url": "http://file.pdf"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendFile"

    @pytest.mark.asyncio
    async def test_should_send_voice(self, service, mock_client):
        await service.send_voice("s1", "c1@c.us", {"url": "http://voice.ogg"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendVoice"

    @pytest.mark.asyncio
    async def test_should_send_video(self, service, mock_client):
        await service.send_video("s1", "c1@c.us", {"url": "http://vid.mp4"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendVideo"

    @pytest.mark.asyncio
    async def test_should_send_location(self, service, mock_client):
        await service.send_location("s1", {"lat": -23.0, "lng": -46.0})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendLocation"

    @pytest.mark.asyncio
    async def test_should_send_contact(self, service, mock_client):
        await service.send_contact("s1", {"name": "Contact"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendContact"

    @pytest.mark.asyncio
    async def test_should_send_link(self, service, mock_client):
        await service.send_link("s1", {"url": "http://link.com"})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendLink"

    @pytest.mark.asyncio
    async def test_should_send_list(self, service, mock_client):
        await service.send_list("s1", {"sections": []})
        call_args = mock_client.request.call_args[0]
        assert call_args[1] == "/api/sendList"

    @pytest.mark.asyncio
    async def test_should_send_buttons_as_text_fallback(self, service, mock_client):
        button_data = {
            "chatId": "c1@c.us",
            "body": "Choose:",
            "buttons": [{"text": "Option 1"}, {"text": "Option 2"}],
        }
        result = await service.send_buttons("s1", button_data)
        assert result is not None
        # Should have sent as text (fallback)
        mock_client.request.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_raise_on_buttons_without_chat_id(self, service, mock_client):
        button_data = {"body": "Choose:", "buttons": []}
        with pytest.raises(Exception):
            await service.send_buttons("s1", button_data)

    @pytest.mark.asyncio
    async def test_should_raise_on_buttons_without_body(self, service, mock_client):
        button_data = {"chatId": "c1@c.us", "buttons": []}
        with pytest.raises(Exception):
            await service.send_buttons("s1", button_data)

    @pytest.mark.asyncio
    async def test_should_send_buttons_with_non_dict_button(self, service, mock_client):
        button_data = {
            "chatId": "c1@c.us",
            "body": "Choose:",
            "buttons": ["Option 1", None, "Option 3"],
        }
        result = await service.send_buttons("s1", button_data)
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_send_buttons_with_message_field(self, service, mock_client):
        button_data = {
            "chatId": "c1@c.us",
            "message": "Pick one:",
            "buttons": [],
        }
        result = await service.send_buttons("s1", button_data)
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_get_recent_messages(self, service, mock_client):
        mock_client.request = AsyncMock(
            return_value=[
                {"fromMe": False, "body": "Hello", "type": "chat"},
                {"fromMe": True, "body": "Hi", "type": "chat"},
                {"fromMe": False, "type": "e2e_notification"},
            ]
        )
        result = await service.get_recent_messages(chat_id="1@c.us", limit=10)
        assert len(result) == 1
        assert result[0]["body"] == "Hello"

    @pytest.mark.asyncio
    async def test_should_return_empty_on_get_recent_messages_non_list(
        self, service, mock_client
    ):
        mock_client.request = AsyncMock(return_value={"error": "bad"})
        result = await service.get_recent_messages()
        assert result == []

    @pytest.mark.asyncio
    async def test_should_return_empty_on_get_recent_messages_exception(
        self, service, mock_client
    ):
        mock_client.request = AsyncMock(side_effect=Exception("error"))
        result = await service.get_recent_messages()
        assert result == []
