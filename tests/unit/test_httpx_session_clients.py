"""Testes unitários para HttpxClient e SessionApiClient."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from src.infrastructure.adapters.httpx_client import HttpxClient
from src.infrastructure.adapters.session_api_client import SessionApiClient


# ── HttpxClient ───────────────────────────────────────────────────────────────


class TestHttpxClient:
    @pytest.fixture
    def client(self):
        return HttpxClient(verify=False, timeout=5.0)

    def test_should_initialize_with_params(self):
        client = HttpxClient(verify=True, timeout=30.0)
        assert client.verify is True
        assert client.timeout == 30.0

    @pytest.mark.asyncio
    async def test_should_return_json_on_successful_get(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "ok"}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.get("http://test.com/api", headers={"X-Api-Key": "key"})
            assert result == {"data": "ok"}

    @pytest.mark.asyncio
    async def test_should_return_none_on_404(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 404

        error = httpx.HTTPStatusError("404", request=MagicMock(), response=mock_response)
        mock_response.raise_for_status = MagicMock(side_effect=error)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(side_effect=error)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.get("http://test.com/api/missing")
            assert result is None

    @pytest.mark.asyncio
    async def test_should_raise_on_non_404_http_error(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 500
        error = httpx.HTTPStatusError("500", request=MagicMock(), response=mock_response)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(side_effect=error)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(httpx.HTTPStatusError):
                await client.get("http://test.com/api")

    @pytest.mark.asyncio
    async def test_should_raise_on_network_error(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(side_effect=Exception("connection refused"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(Exception, match="connection refused"):
                await client.get("http://unreachable.example")

    @pytest.mark.asyncio
    async def test_should_return_json_on_successful_post(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"created": True}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.post("http://test.com/api", json={"key": "value"})
            assert result == {"created": True}

    @pytest.mark.asyncio
    async def test_should_return_conflict_response_on_422(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 422
        mock_response.json.return_value = {"error": "conflict"}
        error = httpx.HTTPStatusError("422", request=MagicMock(), response=mock_response)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(side_effect=error)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.post("http://test.com/api", json={})
            assert result == {"error": "conflict"}

    @pytest.mark.asyncio
    async def test_should_return_conflict_dict_when_422_json_fails(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 422
        mock_response.json.side_effect = Exception("no json")
        error = httpx.HTTPStatusError("422", request=MagicMock(), response=mock_response)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(side_effect=error)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.post("http://test.com/api", json={})
            assert result == {"status": 422, "error": "Conflict"}

    @pytest.mark.asyncio
    async def test_should_raise_on_post_network_error(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.post = AsyncMock(side_effect=Exception("network error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(Exception, match="network error"):
                await client.post("http://test.com/api")

    @pytest.mark.asyncio
    async def test_should_return_json_on_successful_put(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"updated": True}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.put = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.put("http://test.com/api", json={"key": "val"})
            assert result == {"updated": True}

    @pytest.mark.asyncio
    async def test_should_raise_on_put_error(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.put = AsyncMock(side_effect=Exception("put error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(Exception):
                await client.put("http://test.com/api")

    @pytest.mark.asyncio
    async def test_should_return_true_on_successful_delete(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.delete = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.delete("http://test.com/api/item")
            assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_on_delete_error(self, client):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.delete = AsyncMock(side_effect=Exception("delete error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await client.delete("http://test.com/api/item")
            assert result is False

    @pytest.mark.asyncio
    async def test_get_should_use_default_timeout(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            # No timeout specified - should use default
            await client.get("http://test.com", headers=None)
            mock_http.get.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_raise_json_parse_error_on_get(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("bad json")
        mock_response.raise_for_status = MagicMock()
        mock_response.text = "not json"

        with patch("httpx.AsyncClient") as mock_cls:
            mock_http = AsyncMock()
            mock_http.get = AsyncMock(return_value=mock_response)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_http)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with pytest.raises(Exception):
                await client.get("http://test.com")


# ── SessionApiClient ──────────────────────────────────────────────────────────


class TestSessionApiClient:
    @pytest.fixture
    def mock_http_client(self):
        http = MagicMock()
        http.get = AsyncMock(return_value={"name": "default", "status": "WORKING"})
        http.post = AsyncMock(return_value={"name": "default", "status": "STARTING"})
        http.put = AsyncMock(return_value={"name": "default", "status": "WORKING"})
        http.delete = AsyncMock(return_value=True)
        return http

    @pytest.fixture
    def api_client(self, mock_http_client):
        return SessionApiClient("http://waha.test", "api-key-123", mock_http_client)

    def test_should_strip_trailing_slash_from_url(self, mock_http_client):
        client = SessionApiClient("http://waha.test/", "key", mock_http_client)
        assert client.base_url == "http://waha.test"

    def test_should_initialize_with_empty_api_key(self, mock_http_client):
        client = SessionApiClient("http://waha.test", "", mock_http_client)
        assert client.api_key == ""

    @pytest.mark.asyncio
    async def test_should_get_session(self, api_client, mock_http_client):
        result = await api_client.get_session("default")
        assert result["name"] == "default"
        mock_http_client.get.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_get_sessions_list(self, api_client, mock_http_client):
        mock_http_client.get = AsyncMock(return_value=[{"name": "s1"}, {"name": "s2"}])
        result = await api_client.get_sessions()
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_should_return_empty_list_when_get_sessions_not_list(
        self, api_client, mock_http_client
    ):
        mock_http_client.get = AsyncMock(return_value={"error": "bad"})
        result = await api_client.get_sessions()
        assert result == []

    @pytest.mark.asyncio
    async def test_should_create_session(self, api_client, mock_http_client):
        result = await api_client.create_session("new_session", {"key": "val"})
        assert result["name"] == "default"
        mock_http_client.post.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_update_session(self, api_client, mock_http_client):
        result = await api_client.update_session("default", {"key": "val"})
        assert result["name"] == "default"
        mock_http_client.put.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_delete_session(self, api_client, mock_http_client):
        result = await api_client.delete_session("default")
        assert result is True
        mock_http_client.delete.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_start_session(self, api_client, mock_http_client):
        result = await api_client.start_session("default")
        assert result is not None
        mock_http_client.post.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_get_qr_code(self, api_client, mock_http_client):
        mock_http_client.get = AsyncMock(
            return_value={"mimetype": "image/png", "data": "base64data"}
        )
        result = await api_client.get_qr_code("default")
        assert "data" in result

    @pytest.mark.asyncio
    async def test_should_propagate_exception_from_get_qr_code(
        self, api_client, mock_http_client
    ):
        mock_http_client.get = AsyncMock(side_effect=Exception("QR error"))
        with pytest.raises(Exception, match="QR error"):
            await api_client.get_qr_code("default")

    @pytest.mark.asyncio
    async def test_should_use_correct_url_for_session(
        self, api_client, mock_http_client
    ):
        await api_client.get_session("my-session")
        call_args = mock_http_client.get.call_args
        assert "my-session" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_should_create_session_with_start_true(
        self, api_client, mock_http_client
    ):
        await api_client.create_session("new", {})
        call_args = mock_http_client.post.call_args
        payload = call_args[1]["json"]
        assert payload["start"] is True
