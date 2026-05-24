"""Testes unitários para middlewares: request_logger, error_handler, webhook_auth, auth_middleware."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.testclient import TestClient as StarletteTestClient

from src.domain.errors import ValidationError, WAHAError
from src.middleware.error_handler import error_handler
from src.middleware.request_logger import request_logger


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_request(path="/test", method="GET", scope_type="http", headers=None):
    """Build a mock Starlette Request."""
    request = MagicMock()
    request.scope = {"type": scope_type}
    request.method = method
    request.url = MagicMock()
    request.url.path = path
    request.url.__str__ = lambda self: f"http://test{path}"
    request.headers = headers or {}
    request.body = AsyncMock(return_value=b'{"test": true}')
    return request


# ── request_logger ────────────────────────────────────────────────────────────


class TestRequestLogger:
    @pytest.mark.asyncio
    async def test_should_skip_websocket_requests(self):
        request = _make_request(scope_type="websocket")
        mock_response = MagicMock()
        mock_response.headers = {}
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        result = await request_logger(request, call_next)
        assert result is mock_response
        call_next.assert_awaited_once_with(request)

    @pytest.mark.asyncio
    async def test_should_add_response_headers(self):
        request = _make_request(headers={"X-Request-ID": "test-id"})
        mock_response = MagicMock()
        mock_response.headers = {}
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        result = await request_logger(request, call_next)
        assert result.headers["X-Request-ID"] == "test-id"
        assert "X-Response-Time" in result.headers

    @pytest.mark.asyncio
    async def test_should_generate_request_id_when_not_provided(self):
        request = _make_request(headers={})
        mock_response = MagicMock()
        mock_response.headers = {}
        mock_response.status_code = 200
        call_next = AsyncMock(return_value=mock_response)

        result = await request_logger(request, call_next)
        assert "X-Request-ID" in result.headers


# ── error_handler ─────────────────────────────────────────────────────────────


class TestErrorHandler:
    @pytest.mark.asyncio
    async def test_should_skip_websocket_requests(self):
        request = _make_request(scope_type="websocket")
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        result = await error_handler(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_pass_through_normal_response(self):
        request = _make_request()
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        result = await error_handler(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_handle_validation_error(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=ValidationError("bad input", "field", "value"))

        result = await error_handler(request, call_next)
        assert result.status_code == 400

    @pytest.mark.asyncio
    async def test_should_handle_waha_error(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=WAHAError("WAHA down"))

        result = await error_handler(request, call_next)
        assert result.status_code in (400, 500, 503)

    @pytest.mark.asyncio
    async def test_should_handle_json_decode_error(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=json.JSONDecodeError("msg", "", 0))

        result = await error_handler(request, call_next)
        assert result.status_code == 400

    @pytest.mark.asyncio
    async def test_should_handle_generic_exception(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=RuntimeError("unexpected error"))

        result = await error_handler(request, call_next)
        assert result.status_code == 500

    @pytest.mark.asyncio
    async def test_should_extract_message_from_numeric_prefix(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=Exception("422: Validation failed"))

        result = await error_handler(request, call_next)
        assert result.status_code == 500

    @pytest.mark.asyncio
    async def test_should_extract_message_from_json_error_with_exception_key(self):
        request = _make_request()
        err_msg = json.dumps({"exception": {"message": "detailed error"}})
        call_next = AsyncMock(side_effect=Exception(err_msg))

        result = await error_handler(request, call_next)
        assert result.status_code == 500

    @pytest.mark.asyncio
    async def test_should_extract_message_from_json_error_with_message_key(self):
        request = _make_request()
        err_msg = json.dumps({"message": "custom error message"})
        call_next = AsyncMock(side_effect=Exception(err_msg))

        result = await error_handler(request, call_next)
        assert result.status_code == 500

    @pytest.mark.asyncio
    async def test_should_handle_non_json_error_string(self):
        request = _make_request()
        call_next = AsyncMock(side_effect=Exception("{invalid json"))

        result = await error_handler(request, call_next)
        assert result.status_code == 500


# ── webhook_auth ──────────────────────────────────────────────────────────────


class TestWebhookAuthMiddleware:
    @pytest.mark.asyncio
    async def test_should_allow_public_routes_without_secret(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        request = _make_request(path="/health")
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", ""):
            result = await webhook_auth_middleware(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_allow_non_webhook_route_even_with_secret(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        request = _make_request(path="/api/chats")
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", "my-secret"):
            result = await webhook_auth_middleware(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_allow_webhook_without_configured_secret(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        request = _make_request(path="/webhook/receive")
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", ""):
            result = await webhook_auth_middleware(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_allow_webhook_with_valid_hmac_signature(self):
        import hashlib
        import hmac

        from src.middleware.webhook_auth import webhook_auth_middleware

        secret = "my-webhook-secret"
        body = b'{"event": "message"}'
        valid_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()

        request = _make_request(
            path="/webhook/receive",
            headers={"X-WAHA-Signature": valid_sig},
        )
        request.body = AsyncMock(return_value=body)
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", secret):
            result = await webhook_auth_middleware(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_reject_webhook_with_invalid_hmac_signature(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        request = _make_request(
            path="/webhook/receive",
            headers={"X-WAHA-Signature": "wrong-signature"},
        )
        request.body = AsyncMock(return_value=b'{"event": "message"}')
        call_next = AsyncMock()

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", "secret"):
            with pytest.raises(HTTPException) as exc_info:
                await webhook_auth_middleware(request, call_next)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_should_allow_webhook_with_valid_api_key(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        secret = "my-api-key"
        request = _make_request(
            path="/webhook/receive",
            headers={"X-API-Key": secret},
        )
        request.body = AsyncMock(return_value=b'{}')
        mock_response = MagicMock()
        call_next = AsyncMock(return_value=mock_response)

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", secret):
            result = await webhook_auth_middleware(request, call_next)
        assert result is mock_response

    @pytest.mark.asyncio
    async def test_should_handle_exception_and_raise_500(self):
        from src.middleware.webhook_auth import webhook_auth_middleware

        request = _make_request(path="/webhook/receive", headers={"X-WAHA-Signature": "sig"})
        request.body = AsyncMock(side_effect=Exception("body read error"))
        call_next = AsyncMock()

        with patch("src.middleware.webhook_auth.WEBHOOK_SECRET", "secret"):
            with pytest.raises(HTTPException) as exc_info:
                await webhook_auth_middleware(request, call_next)
        assert exc_info.value.status_code == 500


# ── auth_middleware ───────────────────────────────────────────────────────────


class TestAuthMiddlewareDependencies:
    @pytest.mark.asyncio
    async def test_get_current_user_should_return_user_when_valid_token(self):
        from src.middleware.auth_middleware import get_current_user

        mock_user = MagicMock()
        mock_user.is_active = True

        mock_credentials = MagicMock()
        mock_credentials.credentials = "valid-token"

        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(return_value=mock_user)

        result = await get_current_user(
            credentials=mock_credentials, auth_service=mock_auth_service
        )
        assert result is mock_user

    @pytest.mark.asyncio
    async def test_get_current_user_should_raise_401_when_no_user(self):
        from src.middleware.auth_middleware import get_current_user

        mock_credentials = MagicMock()
        mock_credentials.credentials = "invalid-token"

        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(return_value=None)

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=mock_credentials, auth_service=mock_auth_service
            )
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_should_raise_401_on_exception(self):
        from src.middleware.auth_middleware import get_current_user

        mock_credentials = MagicMock()
        mock_credentials.credentials = "some-token"

        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(side_effect=Exception("DB error"))

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(
                credentials=mock_credentials, auth_service=mock_auth_service
            )
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_active_user_should_raise_400_when_inactive(self):
        from src.middleware.auth_middleware import get_current_active_user

        mock_user = MagicMock()
        mock_user.is_active = False

        with pytest.raises(HTTPException) as exc_info:
            await get_current_active_user(current_user=mock_user)
        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_get_current_active_user_should_return_user_when_active(self):
        from src.middleware.auth_middleware import get_current_active_user

        mock_user = MagicMock()
        mock_user.is_active = True

        result = await get_current_active_user(current_user=mock_user)
        assert result is mock_user

    @pytest.mark.asyncio
    async def test_get_optional_current_user_should_return_none_when_no_credentials(self):
        from src.middleware.auth_middleware import get_optional_current_user

        optional_dep = get_optional_current_user()
        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(return_value=None)

        result = await optional_dep(credentials=None, auth_service=mock_auth_service)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_optional_current_user_should_return_user_when_valid(self):
        from src.middleware.auth_middleware import get_optional_current_user

        mock_user = MagicMock()
        mock_credentials = MagicMock()
        mock_credentials.credentials = "token"

        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(return_value=mock_user)

        optional_dep = get_optional_current_user()
        result = await optional_dep(credentials=mock_credentials, auth_service=mock_auth_service)
        assert result is mock_user

    @pytest.mark.asyncio
    async def test_get_optional_current_user_should_return_none_on_exception(self):
        from src.middleware.auth_middleware import get_optional_current_user

        mock_credentials = MagicMock()
        mock_credentials.credentials = "token"

        mock_auth_service = MagicMock()
        mock_auth_service.verify_token = AsyncMock(side_effect=Exception("error"))

        optional_dep = get_optional_current_user()
        result = await optional_dep(credentials=mock_credentials, auth_service=mock_auth_service)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_auth_service_should_return_auth_service_instance(self):
        from src.infrastructure.services.auth_service import AuthService
        from src.middleware.auth_middleware import get_auth_service

        mock_repo = MagicMock()

        with patch(
            "src.middleware.auth_middleware.get_user_repository", return_value=mock_repo
        ):
            result = await get_auth_service()
            assert isinstance(result, AuthService)
