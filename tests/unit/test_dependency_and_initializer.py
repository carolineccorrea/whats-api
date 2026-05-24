"""Testes unitários para dependency_container, waha_session_initializer (get_session_qr/delete), e waha_auto_starter."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ── dependency_container ──────────────────────────────────────────────────────


class TestDependencyContainer:
    def setup_method(self):
        from src.infrastructure.services.dependency_container import reset_singletons
        reset_singletons()

    def teardown_method(self):
        from src.infrastructure.services.dependency_container import reset_singletons
        reset_singletons()

    def test_get_whatsapp_service_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_whatsapp_service
        s1 = get_whatsapp_service()
        s2 = get_whatsapp_service()
        assert s1 is s2

    def test_get_cache_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_cache
        c1 = get_cache()
        c2 = get_cache()
        assert c1 is c2

    def test_get_http_client_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_http_client
        h1 = get_http_client()
        h2 = get_http_client()
        assert h1 is h2

    def test_get_http_client_respects_ssl_verify_env(self):
        from src.infrastructure.services.dependency_container import reset_singletons, get_http_client
        reset_singletons()

        with patch.dict("os.environ", {"SSL_VERIFY": "false"}):
            reset_singletons()
            client = get_http_client()
        assert client is not None
        reset_singletons()

    def test_get_message_service_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_message_service
        m1 = get_message_service()
        m2 = get_message_service()
        assert m1 is m2

    def test_get_session_api_client_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_session_api_client
        c1 = get_session_api_client()
        c2 = get_session_api_client()
        assert c1 is c2

    def test_get_session_initializer_returns_singleton(self):
        from src.infrastructure.services.dependency_container import get_session_initializer
        i1 = get_session_initializer()
        i2 = get_session_initializer()
        assert i1 is i2

    def test_reset_singletons_clears_cache(self):
        from src.infrastructure.services.dependency_container import (
            get_whatsapp_service,
            reset_singletons,
        )
        s1 = get_whatsapp_service()
        reset_singletons()
        s2 = get_whatsapp_service()
        assert s1 is not s2

    def test_get_chats_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_chats_usecase, get_whatsapp_service
        svc = get_whatsapp_service()
        uc = get_chats_usecase(service=svc)
        assert uc is not None

    def test_get_chats_detailed_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_chats_detailed_usecase, get_whatsapp_service
        svc = get_whatsapp_service()
        uc = get_chats_detailed_usecase(service=svc)
        assert uc is not None

    def test_get_chats_with_messages_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase, get_whatsapp_service
        svc = get_whatsapp_service()
        uc = get_chats_with_messages_usecase(service=svc)
        assert uc is not None

    def test_get_chat_messages_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_chat_messages_usecase, get_whatsapp_service
        svc = get_whatsapp_service()
        uc = get_chat_messages_usecase(service=svc)
        assert uc is not None

    def test_get_chat_picture_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_chat_picture_usecase, get_whatsapp_service
        svc = get_whatsapp_service()
        uc = get_chat_picture_usecase(service=svc)
        assert uc is not None

    def test_get_all_chat_pictures_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_all_chat_pictures_usecase, get_whatsapp_service, get_cache
        svc = get_whatsapp_service()
        cache = get_cache()
        uc = get_all_chat_pictures_usecase(service=svc, cache=cache)
        assert uc is not None

    def test_get_send_message_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_send_message_usecase, get_message_service
        msg_svc = get_message_service()
        uc = get_send_message_usecase(message_service=msg_svc)
        assert uc is not None

    def test_get_initialize_session_usecase_factory(self):
        from src.infrastructure.services.dependency_container import get_initialize_session_usecase, get_session_initializer
        initializer = get_session_initializer()
        uc = get_initialize_session_usecase(initializer=initializer)
        assert uc is not None

    def test_get_all_services_returns_dict(self):
        from src.infrastructure.services.dependency_container import get_all_services
        result = get_all_services()
        assert isinstance(result, dict)
        assert "whatsapp_service" in result
        assert "cache_service" in result


# ── waha_session_initializer (get_session_qr / delete_session) ───────────────


class TestWAHASessionInitializerGetQR:
    @pytest.fixture
    def initializer(self):
        from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer
        api_client = MagicMock()
        api_client.get_session = AsyncMock()
        api_client.start_session = AsyncMock()
        api_client.get_qr_code = AsyncMock()
        api_client.delete_session = AsyncMock()
        return WAHASessionInitializer(api_client)

    @pytest.mark.asyncio
    async def test_should_return_error_when_session_not_found(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value=None)

        result = await initializer.get_session_qr("default")
        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_should_return_scan_qr_code_when_status_is_scan_qr(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value={"status": "SCAN_QR_CODE"})
        initializer.api_client.get_qr_code = AsyncMock(
            return_value={"data": "base64encodedqr==", "mimetype": "image/png"}
        )

        result = await initializer.get_session_qr("default")
        assert result["status"] == "SCAN_QR_CODE"
        assert result["qrcode"] == "base64encodedqr=="

    @pytest.mark.asyncio
    async def test_should_return_waiting_message_when_qr_code_not_yet_available(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value={"status": "SCAN_QR_CODE"})
        initializer.api_client.get_qr_code = AsyncMock(return_value={"no_data_key": True})

        result = await initializer.get_session_qr("default")
        assert result["status"] == "SCAN_QR_CODE"
        assert result["qrcode"] is None

    @pytest.mark.asyncio
    async def test_should_handle_qr_endpoint_exception(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value={"status": "SCAN_QR_CODE"})
        initializer.api_client.get_qr_code = AsyncMock(side_effect=Exception("endpoint error"))

        result = await initializer.get_session_qr("default")
        assert result["status"] == "SCAN_QR_CODE"

    @pytest.mark.asyncio
    async def test_should_start_session_when_stopped_and_return_qr(self, initializer):
        import asyncio as _asyncio

        session_after_start = {"status": "SCAN_QR_CODE"}
        initializer.api_client.get_session = AsyncMock(
            side_effect=[{"status": "STOPPED"}, session_after_start]
        )
        initializer.api_client.start_session = AsyncMock()
        initializer.api_client.get_qr_code = AsyncMock(
            return_value={"data": "qr_after_start", "mimetype": "image/png"}
        )

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await initializer.get_session_qr("default")

        assert result["status"] == "SCAN_QR_CODE"

    @pytest.mark.asyncio
    async def test_should_return_status_when_session_not_in_scan(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value={"status": "WORKING"})

        result = await initializer.get_session_qr("default")
        assert result["status"] == "WORKING"
        assert result["qrcode"] is None

    @pytest.mark.asyncio
    async def test_should_handle_start_session_exception(self, initializer):
        initializer.api_client.get_session = AsyncMock(return_value={"status": "STOPPED"})
        initializer.api_client.start_session = AsyncMock(side_effect=Exception("start failed"))

        with patch("asyncio.sleep", new_callable=AsyncMock):
            # Should not raise but status might be non-SCAN_QR_CODE
            result = await initializer.get_session_qr("default")
        assert "status" in result


class TestWAHASessionInitializerDeleteSession:
    @pytest.fixture
    def initializer(self):
        from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer
        api_client = MagicMock()
        api_client.delete_session = AsyncMock(return_value=True)
        return WAHASessionInitializer(api_client)

    @pytest.mark.asyncio
    async def test_should_return_true_on_success(self, initializer):
        initializer.api_client.delete_session = AsyncMock(return_value=True)
        result = await initializer.delete_session("default")
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_on_failure(self, initializer):
        initializer.api_client.delete_session = AsyncMock(return_value=False)
        result = await initializer.delete_session("default")
        assert result is False


# ── waha_auto_starter (extended) ──────────────────────────────────────────────


class TestWAHASessionAutoStarterExtended:
    @pytest.fixture
    def starter(self):
        from src.infrastructure.services.waha_auto_starter import WAHASessionAutoStarter
        s = WAHASessionAutoStarter()
        s.session_name = "default"
        s.auto_start_enabled = True
        s.base_url = "http://fake-waha"
        s.api_key = "test-key"
        return s

    @pytest.mark.asyncio
    async def test_get_session_status_returns_status(self, starter):
        mock_resp = MagicMock(status_code=200)
        mock_resp.json = MagicMock(return_value={"status": "WORKING"})

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.get_session_status()
        assert result == "WORKING"

    @pytest.mark.asyncio
    async def test_get_session_status_returns_none_on_404(self, starter):
        mock_resp = MagicMock(status_code=404)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.get_session_status()
        assert result is None

    @pytest.mark.asyncio
    async def test_get_session_status_returns_none_on_error_code(self, starter):
        mock_resp = MagicMock(status_code=500, text="error")

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.get_session_status()
        assert result is None

    @pytest.mark.asyncio
    async def test_get_session_status_returns_none_on_exception(self, starter):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(side_effect=Exception("network error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.get_session_status()
        assert result is None

    @pytest.mark.asyncio
    async def test_start_session_returns_true_on_201(self, starter):
        mock_resp = MagicMock(status_code=201)

        with patch("httpx.AsyncClient") as mock_cls, patch("asyncio.sleep", new_callable=AsyncMock):
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_start_session_handles_422_existing_session(self, starter):
        put_resp = MagicMock(status_code=200)
        start_resp = MagicMock(status_code=200)
        post_resp = MagicMock(status_code=422)

        with patch("httpx.AsyncClient") as mock_cls, patch("asyncio.sleep", new_callable=AsyncMock):
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=[post_resp, start_resp])
            mock_client.put = AsyncMock(return_value=put_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_start_session_returns_false_on_unexpected_status(self, starter):
        mock_resp = MagicMock(status_code=503, text="service unavailable")

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.start_session()
        assert result is False

    @pytest.mark.asyncio
    async def test_start_session_returns_false_on_exception(self, starter):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(side_effect=Exception("network error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.start_session()
        assert result is False

    @pytest.mark.asyncio
    async def test_configure_webhook_returns_true_on_200(self, starter):
        mock_resp = MagicMock(status_code=200)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.configure_webhook()
        assert result is True

    @pytest.mark.asyncio
    async def test_configure_webhook_returns_false_on_failure(self, starter):
        mock_resp = MagicMock(status_code=400, text="bad request")
        mock_resp.json = MagicMock(return_value={"error": "bad"})

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.configure_webhook()
        assert result is False

    @pytest.mark.asyncio
    async def test_configure_webhook_returns_false_on_exception(self, starter):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.put = AsyncMock(side_effect=Exception("network error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.configure_webhook()
        assert result is False

    @pytest.mark.asyncio
    async def test_ensure_webhook_configured_ok_when_already_set(self, starter):
        session_data = {
            "config": {
                "webhooks": [{"url": "http://my-webhook/events"}],
                "noweb": {"store": {"enabled": True, "fullSync": True}},
            }
        }
        mock_resp = MagicMock(status_code=200)
        mock_resp.json = MagicMock(return_value=session_data)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.ensure_webhook_configured()
        assert result is True

    @pytest.mark.asyncio
    async def test_ensure_webhook_configured_reapplies_when_missing(self, starter):
        session_data = {"config": {"webhooks": [], "noweb": {"store": {"enabled": False}}}}
        mock_resp = MagicMock(status_code=200)
        mock_resp.json = MagicMock(return_value=session_data)

        with patch("httpx.AsyncClient") as mock_cls, \
             patch.object(starter, "configure_webhook", new_callable=AsyncMock, return_value=True):
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.ensure_webhook_configured()
        assert result is True

    @pytest.mark.asyncio
    async def test_ensure_webhook_returns_false_on_non_200(self, starter):
        mock_resp = MagicMock(status_code=404)

        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(return_value=mock_resp)
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.ensure_webhook_configured()
        assert result is False

    @pytest.mark.asyncio
    async def test_ensure_webhook_returns_false_on_exception(self, starter):
        with patch("httpx.AsyncClient") as mock_cls:
            mock_client = AsyncMock()
            mock_client.get = AsyncMock(side_effect=Exception("error"))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.ensure_webhook_configured()
        assert result is False

    @pytest.mark.asyncio
    async def test_wait_for_waha_returns_true_when_healthy(self, starter):
        starter.check_waha_health = AsyncMock(return_value=True)
        result = await starter.wait_for_waha_availability(max_attempts=2, delay=0.001)
        assert result is True

    @pytest.mark.asyncio
    async def test_wait_for_waha_returns_false_when_never_healthy(self, starter):
        starter.check_waha_health = AsyncMock(return_value=False)
        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await starter.wait_for_waha_availability(max_attempts=2, delay=0.001)
        assert result is False

    @pytest.mark.asyncio
    async def test_try_acquire_startup_lock_returns_true_when_no_redis(self, starter):
        with patch.dict("os.environ", {"REDIS_URL": ""}):
            result = await starter._try_acquire_startup_lock()
        assert result is True

    @pytest.mark.asyncio
    async def test_try_acquire_startup_lock_returns_true_when_redis_unavailable(self, starter):
        mock_redis_cls = MagicMock()
        mock_r = AsyncMock()
        mock_r.set = AsyncMock(side_effect=Exception("connection refused"))
        mock_r.aclose = AsyncMock()
        mock_redis_cls.from_url = MagicMock(return_value=mock_r)

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}), \
             patch.dict("sys.modules", {"redis": MagicMock(), "redis.asyncio": mock_redis_cls}):
            result = await starter._try_acquire_startup_lock()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_returns_true_when_working(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="WORKING")
        starter.ensure_webhook_configured = AsyncMock(return_value=True)

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_returns_true_when_scan_qr(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="SCAN_QR_CODE")

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_returns_true_when_starting(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="STARTING")

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_creates_new_session_when_not_exists(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value=None)
        starter.start_session = AsyncMock(return_value=True)

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_restarts_stopped_session(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="STOPPED")
        starter.start_session = AsyncMock(return_value=True)

        with patch("httpx.AsyncClient") as mock_cls, patch("asyncio.sleep", new_callable=AsyncMock):
            mock_client = AsyncMock()
            mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))
            mock_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_handles_unknown_status(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="UNKNOWN_STATUS")
        starter.ensure_webhook_configured = AsyncMock(return_value=True)

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_returns_true_when_lock_not_acquired(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=False)
        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_auto_start_returns_false_when_waha_unavailable(self, starter):
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.wait_for_waha_availability = AsyncMock(return_value=False)

        result = await starter.auto_start_session()
        assert result is False


class TestStartWAHASessionOnStartup:
    @pytest.mark.asyncio
    async def test_should_skip_when_auto_start_disabled(self):
        from src.infrastructure.services import waha_auto_starter as _module

        with patch.object(_module.waha_auto_starter, "auto_start_enabled", False):
            with patch("asyncio.create_task") as mock_create:
                await _module.start_waha_session_on_startup()
                mock_create.assert_not_called()

    @pytest.mark.asyncio
    async def test_should_create_tasks_when_enabled(self):
        from src.infrastructure.services import waha_auto_starter as _module

        with patch.object(_module.waha_auto_starter, "auto_start_enabled", True):
            with patch("asyncio.create_task") as mock_create:
                mock_create.return_value = MagicMock()
                await _module.start_waha_session_on_startup()
                assert mock_create.call_count == 2
