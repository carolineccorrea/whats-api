"""Extended unit tests for WAHASessionAutoStarter — uncovered branches."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.infrastructure.services.waha_auto_starter import WAHASessionAutoStarter


# ── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture
def starter() -> WAHASessionAutoStarter:
    s = WAHASessionAutoStarter()
    s.session_name = "default"
    s.auto_start_enabled = True
    s.base_url = "http://fake-waha"
    s.api_key = "test-key"
    return s


def _mock_response(status_code=200, json_data=None, text=""):
    r = MagicMock()
    r.status_code = status_code
    if json_data is not None:
        r.json = MagicMock(return_value=json_data)
    else:
        r.json = MagicMock(side_effect=Exception("not JSON"))
    r.text = text
    return r


# ── configure_webhook — json() fails → falls back to response.text ──────────

class TestConfigureWebhookFallback:
    @pytest.mark.asyncio
    async def test_should_fallback_to_text_when_json_decode_fails(self, starter):
        """Lines 218-219: response.json() raises → response.text used."""
        response = _mock_response(status_code=500, text="Internal Server Error")

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.put = AsyncMock(return_value=response)

        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await starter.configure_webhook()
        assert result is False


# ── ensure_webhook_configured — various branches ──────────────────────────────

class TestEnsureWebhookConfigured:
    @pytest.mark.asyncio
    async def test_should_reapply_when_webhook_not_ok(self, starter):
        """Lines 247-249: webhook missing → reapply."""
        session_data = {"config": {"webhooks": [], "noweb": {"store": {"enabled": True, "fullSync": True}}}}
        response = _mock_response(status_code=200, json_data=session_data)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=response)

        starter.configure_webhook = AsyncMock(return_value=True)
        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await starter.ensure_webhook_configured()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_reapply_when_full_sync_not_ok(self, starter):
        """Lines 249-252: fullSync disabled → reapply."""
        session_data = {
            "config": {
                "webhooks": [{"url": "http://host/webhook"}],
                "noweb": {"store": {"enabled": False, "fullSync": False}}
            }
        }
        response = _mock_response(status_code=200, json_data=session_data)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=response)

        starter.configure_webhook = AsyncMock(return_value=True)
        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await starter.ensure_webhook_configured()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_log_error_when_configure_fails(self, starter):
        """Line 256: configure_webhook returns False → logs error."""
        session_data = {"config": {"webhooks": [], "noweb": {"store": {"enabled": False, "fullSync": False}}}}
        response = _mock_response(status_code=200, json_data=session_data)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=response)

        starter.configure_webhook = AsyncMock(return_value=False)
        with patch("httpx.AsyncClient", return_value=mock_client):
            result = await starter.ensure_webhook_configured()
        assert result is False


# ── _try_acquire_startup_lock — lock not acquired branch ─────────────────────

class TestTryAcquireStartupLock:
    @pytest.mark.asyncio
    async def test_should_return_false_when_lock_not_acquired(self, starter):
        """Lines 304-305: redis.set returns None (lock not acquired) → False."""
        mock_redis = AsyncMock()
        mock_redis.set = AsyncMock(return_value=None)  # already locked
        mock_redis.aclose = AsyncMock()

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}):
            with patch("redis.asyncio.from_url", return_value=mock_redis):
                result = await starter._try_acquire_startup_lock()
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_true_when_lock_acquired(self, starter):
        """Lines 302-303: redis.set returns True (lock acquired) → True."""
        mock_redis = AsyncMock()
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.aclose = AsyncMock()

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}):
            with patch("redis.asyncio.from_url", return_value=mock_redis):
                result = await starter._try_acquire_startup_lock()
        assert result is True


# ── auto_start_session — STARTING and unknown status branches ─────────────────

class TestAutoStartSessionMoreBranches:
    @pytest.mark.asyncio
    async def test_should_return_true_when_session_is_starting(self, starter):
        """Lines 351-353: STARTING status → return True."""
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="STARTING")
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)

        result = await starter.auto_start_session()
        assert result is True

    @pytest.mark.asyncio
    async def test_should_handle_unknown_status(self, starter):
        """Lines 370-373: unknown status → ensure_webhook and return True."""
        starter.wait_for_waha_availability = AsyncMock(return_value=True)
        starter.get_session_status = AsyncMock(return_value="UNKNOWN_STATUS")
        starter._try_acquire_startup_lock = AsyncMock(return_value=True)
        starter.ensure_webhook_configured = AsyncMock(return_value=True)

        result = await starter.auto_start_session()
        assert result is True
        starter.ensure_webhook_configured.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_skip_when_lock_not_acquired(self, starter):
        """Line 324-325: lock not acquired → return True immediately."""
        starter._try_acquire_startup_lock = AsyncMock(return_value=False)

        result = await starter.auto_start_session()
        assert result is True


# ── monitor_and_recover_session — loop body ───────────────────────────────────

class TestMonitorAndRecoverSession:
    @pytest.mark.asyncio
    async def test_should_restart_on_failed_status(self, starter):
        """Lines 410-441: FAILED status triggers stop + restart."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 5:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="FAILED")
        starter.start_session = AsyncMock(return_value=True)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("httpx.AsyncClient", return_value=mock_client):
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise
        starter.start_session.assert_called()

    @pytest.mark.asyncio
    async def test_should_restart_on_stopped_status(self, starter):
        """Line 410: STOPPED also triggers restart branch."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="STOPPED")
        starter.start_session = AsyncMock(return_value=False)  # fails

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("httpx.AsyncClient", return_value=mock_client):
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise

    @pytest.mark.asyncio
    async def test_should_recreate_session_when_none(self, starter):
        """Lines 400-408: session None → start_session called."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value=None)
        starter.start_session = AsyncMock(return_value=True)

        with patch("asyncio.sleep", side_effect=sleep_side):
            try:
                await starter.monitor_and_recover_session()
            except Exception as e:
                if "stop loop" not in str(e):
                    raise
        starter.start_session.assert_called()

    @pytest.mark.asyncio
    async def test_should_check_webhook_when_working(self, starter):
        """Lines 452-469: WORKING status → periodic webhook check."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="WORKING")
        starter.ensure_webhook_configured = AsyncMock(return_value=True)

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("time.time", return_value=9999999.0):  # force webhook check
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise
        starter.ensure_webhook_configured.assert_called()

    @pytest.mark.asyncio
    async def test_should_handle_scan_qr_code_status(self, starter):
        """Line 470-471: SCAN_QR_CODE logs info."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="SCAN_QR_CODE")

        with patch("asyncio.sleep", side_effect=sleep_side):
            try:
                await starter.monitor_and_recover_session()
            except Exception as e:
                if "stop loop" not in str(e):
                    raise

    @pytest.mark.asyncio
    async def test_should_handle_starting_status_in_monitor(self, starter):
        """Line 473: STARTING status → debug log."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="STARTING")

        with patch("asyncio.sleep", side_effect=sleep_side):
            try:
                await starter.monitor_and_recover_session()
            except Exception as e:
                if "stop loop" not in str(e):
                    raise

    @pytest.mark.asyncio
    async def test_should_handle_unknown_status_in_monitor(self, starter):
        """Lines 475-478: unknown status resets counter."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="TOTALLY_UNKNOWN")

        with patch("asyncio.sleep", side_effect=sleep_side):
            try:
                await starter.monitor_and_recover_session()
            except Exception as e:
                if "stop loop" not in str(e):
                    raise

    @pytest.mark.asyncio
    async def test_should_handle_inner_exception_in_monitor(self, starter):
        """Lines 480-482: inner exception → sleep(10) and continue."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise Exception("stop loop")

        # get_session_status raises to trigger the inner except
        starter.get_session_status = AsyncMock(side_effect=Exception("status error"))

        with patch("asyncio.sleep", side_effect=sleep_side):
            try:
                await starter.monitor_and_recover_session()
            except Exception as e:
                if "stop loop" not in str(e):
                    raise

    @pytest.mark.asyncio
    async def test_should_trigger_critical_warning_after_max_failures(self, starter):
        """Lines 444-450: 3 consecutive failures → critical warning + sleep(300)."""
        # Each FAILED cycle: sleep(60), sleep(retry_delay), sleep(2) in httpx
        # After 3 failures: sleep(300), then another sleep(60) → raise
        sleep_calls = []

        async def sleep_side(n):
            sleep_calls.append(n)
            if len(sleep_calls) >= 11:  # 3*(3 sleeps) + 1 sleep(300) + 1 more
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="FAILED")
        starter.start_session = AsyncMock(return_value=False)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=MagicMock(status_code=200))

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("httpx.AsyncClient", return_value=mock_client):
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise
        # Should have called sleep(300) after max failures
        assert 300 in sleep_calls

    @pytest.mark.asyncio
    async def test_should_handle_stop_exception_in_restart(self, starter):
        """Lines 440-441: httpx.AsyncClient raises during stop → logged, continues."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 3:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="FAILED")
        starter.start_session = AsyncMock(return_value=True)

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(side_effect=Exception("connection refused"))
        mock_client.__aexit__ = AsyncMock(return_value=None)

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("httpx.AsyncClient", return_value=mock_client):
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise

    @pytest.mark.asyncio
    async def test_should_handle_webhook_check_exception_in_monitor(self, starter):
        """Lines 468-469: ensure_webhook_configured raises → logged, continues."""
        call_count = 0

        async def sleep_side(n):
            nonlocal call_count
            call_count += 1
            if call_count >= 2:
                raise Exception("stop loop")

        starter.get_session_status = AsyncMock(return_value="WORKING")
        starter.ensure_webhook_configured = AsyncMock(side_effect=Exception("webhook error"))

        with patch("asyncio.sleep", side_effect=sleep_side):
            with patch("time.time", return_value=9999999.0):
                try:
                    await starter.monitor_and_recover_session()
                except Exception as e:
                    if "stop loop" not in str(e):
                        raise


# ── start_waha_session_on_startup — exception path ────────────────────────────

class TestStartWahaSessionOnStartup:
    @pytest.mark.asyncio
    async def test_should_log_error_on_exception(self):
        """Lines 509-510: exception in startup → error logged."""
        from src.infrastructure.services import waha_auto_starter as _module

        original = _module.waha_auto_starter
        mock_starter = MagicMock()
        mock_starter.auto_start_enabled = True
        mock_starter.session_name = "default"
        mock_starter.auto_start_session = MagicMock(side_effect=Exception("startup error"))

        # asyncio.create_task raises when called with a coroutine that errs
        with patch.object(_module, "waha_auto_starter", mock_starter):
            with patch("asyncio.create_task", side_effect=Exception("task creation failed")):
                # Should not raise — errors are caught
                await _module.start_waha_session_on_startup()
