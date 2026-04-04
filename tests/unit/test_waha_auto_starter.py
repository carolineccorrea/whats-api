"""
Testes unitários para WAHASessionAutoStarter.

Foco: lógica de decisão no auto_start_session e no monitor,
sem fazer chamadas HTTP reais (mocks).
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.services.waha_auto_starter import WAHASessionAutoStarter

# ── fixtures ───────────────────────────────────────────────────────────────


@pytest.fixture
def starter() -> WAHASessionAutoStarter:
    """Instância isolada com auto_start habilitado."""
    s = WAHASessionAutoStarter()
    s.session_name = "default"
    s.auto_start_enabled = True
    s.base_url = "http://fake-waha"
    s.api_key = "test-key"
    return s


# ── check_waha_health ───────────────────────────────────────────────────────


class TestCheckWahaHealth:
    @pytest.mark.asyncio
    async def test_should_return_true_when_waha_responds_200(self, starter):
        mock_resp = MagicMock(status_code=200)
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.check_waha_health()

        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_when_waha_unavailable(self, starter):
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(side_effect=Exception("connection refused"))
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.check_waha_health()

        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_when_waha_responds_non_200(self, starter):
        mock_resp = MagicMock(status_code=503)
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.check_waha_health()

        assert result is False


# ── auto_start_session (lógica de decisão) ─────────────────────────────────


class TestAutoStartSession:
    @pytest.mark.asyncio
    async def test_should_create_session_when_none_exists(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value=None)
        starter.start_session = AsyncMock(return_value=True)

        result = await starter.auto_start_session()

        starter.start_session.assert_awaited_once()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_not_restart_when_session_is_working(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="WORKING")
        starter.ensure_webhook_configured = AsyncMock(return_value=True)
        starter.start_session = AsyncMock()

        result = await starter.auto_start_session()

        starter.start_session.assert_not_awaited()
        starter.ensure_webhook_configured.assert_awaited_once()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_not_restart_when_waiting_qr_code(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="SCAN_QR_CODE")
        starter.start_session = AsyncMock()

        result = await starter.auto_start_session()

        starter.start_session.assert_not_awaited()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_restart_when_session_is_stopped(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="STOPPED")
        starter.start_session = AsyncMock(return_value=True)

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.auto_start_session()

        starter.start_session.assert_awaited_once()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_restart_when_session_is_failed(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="FAILED")
        starter.start_session = AsyncMock(return_value=True)

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.auto_start_session()

        starter.start_session.assert_awaited_once()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_when_waha_unavailable(self, starter):
        starter.wait_for_waha_availability = AsyncMock(return_value=False)
        starter.start_session = AsyncMock()

        result = await starter.auto_start_session()

        starter.start_session.assert_not_awaited()
        assert result is False


# ── configure_webhook ───────────────────────────────────────────────────────


class TestConfigureWebhook:
    @pytest.mark.asyncio
    async def test_should_return_true_when_webhook_configured_successfully(self, starter):
        mock_resp = MagicMock(status_code=200)
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.configure_webhook()

        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_when_webhook_configuration_fails(self, starter):
        mock_resp = MagicMock(status_code=500)
        mock_resp.json.return_value = {"error": "internal"}
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.configure_webhook()

        assert result is False

    @pytest.mark.asyncio
    async def test_should_not_include_name_in_put_body(self, starter):
        """PUT /api/sessions/{name} não deve incluir 'name' no body (vai no path)."""
        captured_payload: dict = {}

        async def fake_put(url, json=None, headers=None):
            captured_payload.update(json or {})
            return MagicMock(status_code=200)

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(side_effect=fake_put)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            await starter.configure_webhook()

        assert "name" not in captured_payload, "PUT body não deve conter 'name'"
        assert "config" in captured_payload


# ── start_session — endpoint correto ───────────────────────────────────────


class TestStartSession:
    @pytest.mark.asyncio
    async def test_should_use_post_sessions_endpoint(self, starter):
        """Deve usar POST /api/sessions (não /api/sessions/start)."""
        called_url: list[str] = []

        async def fake_post(url, json=None, headers=None):
            called_url.append(url)
            return MagicMock(status_code=201)

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=fake_post)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with patch("asyncio.sleep", new_callable=AsyncMock):
                await starter.start_session()

        assert called_url, "POST deve ter sido chamado"
        assert called_url[0].endswith(
            "/api/sessions"
        ), f"Endpoint errado: {called_url[0]} — deve terminar em /api/sessions"

    @pytest.mark.asyncio
    async def test_should_include_start_true_and_webhook_in_payload(self, starter):
        """Payload deve incluir start:true e webhooks embutidos."""
        captured_payload: dict = {}

        async def fake_post(url, json=None, headers=None):
            captured_payload.update(json or {})
            return MagicMock(status_code=201)

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=fake_post)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            with patch("asyncio.sleep", new_callable=AsyncMock):
                await starter.start_session()

        assert captured_payload.get("start") is True
        config = captured_payload.get("config", {})
        assert config.get("noweb", {}).get("store", {}).get("fullSync") is True
        webhooks = config.get("webhooks", [])
        assert len(webhooks) > 0, "Webhook deve estar embutido na criação"

    @pytest.mark.asyncio
    async def test_should_return_false_when_creation_fails(self, starter):
        mock_resp = MagicMock(status_code=422, text="unprocessable")
        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.start_session()

        assert result is False
