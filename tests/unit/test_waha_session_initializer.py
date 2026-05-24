"""Testes unitários para WAHASessionInitializer."""

from __future__ import annotations

from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from src.infrastructure.adapters.waha_session_initializer import WAHASessionInitializer


def _make_api_client(get_session_return=None):
    client = MagicMock()
    client.get_session = AsyncMock(return_value=get_session_return)
    client.create_session = AsyncMock(return_value={"name": "default", "status": "STARTING"})
    client.update_session = AsyncMock(return_value={"name": "default", "status": "WORKING"})
    client.get_sessions = AsyncMock(return_value=[])
    return client


def _make_session(store_enabled=True, full_sync=True, has_webhook=True) -> Dict[str, Any]:
    webhooks = [{"url": "http://webhook.test"}] if has_webhook else []
    return {
        "name": "default",
        "status": "WORKING",
        "config": {
            "noweb": {"store": {"enabled": store_enabled, "fullSync": full_sync}},
            "webhooks": webhooks,
        },
    }


class TestEnsureSessionExists:
    @pytest.mark.asyncio
    async def test_should_create_session_when_not_exists(self):
        client = _make_api_client(get_session_return=None)
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.ensure_session_exists("default")
        client.create_session.assert_awaited_once()
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_return_existing_session_when_config_ok(self):
        session = _make_session(store_enabled=True, full_sync=True, has_webhook=True)
        client = _make_api_client(get_session_return=session)
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.ensure_session_exists("default")
        client.update_session.assert_not_awaited()
        assert result == session

    @pytest.mark.asyncio
    async def test_should_update_session_when_store_disabled(self):
        session = _make_session(store_enabled=False, full_sync=True, has_webhook=True)
        client = _make_api_client(get_session_return=session)
        initializer = WAHASessionInitializer(api_client=client)

        await initializer.ensure_session_exists("default")
        client.update_session.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_update_session_when_full_sync_false(self):
        session = _make_session(store_enabled=True, full_sync=False, has_webhook=True)
        client = _make_api_client(get_session_return=session)
        initializer = WAHASessionInitializer(api_client=client)

        await initializer.ensure_session_exists("default")
        client.update_session.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_update_session_when_webhook_missing(self):
        session = _make_session(store_enabled=True, full_sync=True, has_webhook=False)
        client = _make_api_client(get_session_return=session)
        initializer = WAHASessionInitializer(api_client=client)

        await initializer.ensure_session_exists("default")
        client.update_session.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_raise_on_401_auth_error(self):
        mock_response = MagicMock()
        mock_response.status_code = 401
        error = httpx.HTTPStatusError("401", request=MagicMock(), response=mock_response)

        client = MagicMock()
        client.get_session = AsyncMock(side_effect=error)
        initializer = WAHASessionInitializer(api_client=client)

        with pytest.raises(httpx.HTTPStatusError):
            await initializer.ensure_session_exists("default")

    @pytest.mark.asyncio
    async def test_should_raise_on_403_auth_error(self):
        mock_response = MagicMock()
        mock_response.status_code = 403
        error = httpx.HTTPStatusError("403", request=MagicMock(), response=mock_response)

        client = MagicMock()
        client.get_session = AsyncMock(side_effect=error)
        initializer = WAHASessionInitializer(api_client=client)

        with pytest.raises(httpx.HTTPStatusError):
            await initializer.ensure_session_exists("default")

    @pytest.mark.asyncio
    async def test_should_create_session_when_general_exception_on_get(self):
        client = MagicMock()
        client.get_session = AsyncMock(side_effect=Exception("connection refused"))
        client.create_session = AsyncMock(return_value={"name": "default"})
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.ensure_session_exists("default")
        client.create_session.assert_awaited_once()
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_merge_custom_config(self):
        client = _make_api_client(get_session_return=None)
        initializer = WAHASessionInitializer(api_client=client)

        await initializer.ensure_session_exists("default", config={"extra": "value"})
        call_args = client.create_session.call_args
        config_passed = call_args[0][1]
        assert config_passed.get("extra") == "value"


class TestGetSessionStatus:
    @pytest.mark.asyncio
    async def test_should_return_session_status(self):
        session = _make_session()
        client = _make_api_client(get_session_return=session)
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.get_session_status("default")
        assert result == session

    @pytest.mark.asyncio
    async def test_should_return_none_when_session_not_found(self):
        client = _make_api_client(get_session_return=None)
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.get_session_status("nonexistent")
        assert result is None


class TestListSessions:
    @pytest.mark.asyncio
    async def test_should_return_list_of_sessions(self):
        sessions = [_make_session()]
        client = _make_api_client()
        client.get_sessions = AsyncMock(return_value=sessions)
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.list_sessions()
        assert result == sessions

    @pytest.mark.asyncio
    async def test_should_return_empty_list_when_no_sessions(self):
        client = _make_api_client()
        client.get_sessions = AsyncMock(return_value=[])
        initializer = WAHASessionInitializer(api_client=client)

        result = await initializer.list_sessions()
        assert result == []
