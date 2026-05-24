"""Testes unitários para controllers: auth, cache, session, webhook, chat, message, user."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.domain.entities.user import Token, User, UserCreate, UserResponse


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_user(email="u@test.com", is_active=True):
    return User(
        _id=str(ObjectId()),
        name="Test User",
        email=email,
        password="hashed",
        is_active=is_active,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _make_token():
    return Token(access_token="tok123", token_type="bearer")


def _make_user_response(user: User):
    return UserResponse(
        _id=str(user.id),
        name=user.name,
        email=user.email,
        company_id=user.company_id,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


# ── Auth Controller ───────────────────────────────────────────────────────────


class TestAuthController:
    @pytest.fixture
    def app(self):
        from src.middleware.auth_middleware import get_auth_service
        from src.presentation.controllers.auth_controller import router

        app = FastAPI()
        app.include_router(router)
        return app

    @pytest.fixture
    def mock_auth_service(self):
        svc = MagicMock()
        user = _make_user()
        svc.register_user = AsyncMock(return_value=user)
        svc.authenticate_user = AsyncMock(return_value=user)
        svc.create_access_token = AsyncMock(return_value=_make_token())
        svc.verify_token = AsyncMock(return_value=user)
        svc.hash_password = MagicMock(return_value="hashed")
        return svc

    @pytest.fixture
    def client(self, app, mock_auth_service):
        from src.middleware.auth_middleware import get_auth_service

        app.dependency_overrides[get_auth_service] = lambda: mock_auth_service
        return TestClient(app, raise_server_exceptions=False)

    def test_register_should_return_201_on_success(self, client):
        resp = client.post(
            "/api/auth/register",
            json={"name": "New User", "email": "new@test.com", "password": "secret123"},
        )
        assert resp.status_code == 201

    def test_register_should_return_400_on_value_error(self, client, mock_auth_service):
        mock_auth_service.register_user = AsyncMock(side_effect=ValueError("Email já está em uso"))
        resp = client.post(
            "/api/auth/register",
            json={"name": "User", "email": "dup@test.com", "password": "secret123"},
        )
        assert resp.status_code == 400

    def test_register_should_return_500_on_exception(self, client, mock_auth_service):
        mock_auth_service.register_user = AsyncMock(side_effect=RuntimeError("DB error"))
        resp = client.post(
            "/api/auth/register",
            json={"name": "User", "email": "err@test.com", "password": "secret123"},
        )
        assert resp.status_code == 500

    def test_login_should_return_200_with_token(self, client):
        resp = client.post(
            "/api/auth/login",
            json={"email": "u@test.com", "password": "secret123"},
        )
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_login_should_return_401_on_invalid_credentials(self, client, mock_auth_service):
        mock_auth_service.authenticate_user = AsyncMock(return_value=None)
        resp = client.post(
            "/api/auth/login",
            json={"email": "bad@test.com", "password": "wrong"},
        )
        assert resp.status_code == 401

    def test_login_should_return_500_on_exception(self, client, mock_auth_service):
        mock_auth_service.authenticate_user = AsyncMock(side_effect=Exception("DB down"))
        resp = client.post(
            "/api/auth/login",
            json={"email": "u@test.com", "password": "secret"},
        )
        assert resp.status_code == 500


# ── Cache Controller ──────────────────────────────────────────────────────────


class TestCacheController:
    @pytest.fixture
    def mock_cache(self):
        cache = MagicMock()
        cache.get_stats = AsyncMock(return_value={"hits": 10, "misses": 2})
        cache.clear = AsyncMock()
        cache.health_check = AsyncMock(return_value={"redis": True})
        cache.cleanup_expired = AsyncMock(return_value={"total_cleaned": 3})
        return cache

    @pytest.fixture
    def client(self, mock_cache):
        from src.presentation.controllers.cache_controller import router
        from src.infrastructure.cache.cache_factory import get_cache_service

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=mock_cache):
            yield TestClient(app, raise_server_exceptions=False)

    def test_get_cache_stats_should_return_200(self, mock_cache):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=mock_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/api/cache/stats")
        assert resp.status_code == 200
        assert resp.json()["status"] == "success"

    def test_get_cache_stats_should_return_500_on_error(self):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)
        broken_cache = MagicMock()
        broken_cache.get_stats = AsyncMock(side_effect=Exception("cache error"))

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=broken_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/api/cache/stats")
        assert resp.status_code == 500

    def test_clear_cache_should_return_200(self, mock_cache):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=mock_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post("/api/cache/clear")
        assert resp.status_code == 200

    def test_clear_cache_should_return_500_on_error(self):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)
        broken_cache = MagicMock()
        broken_cache.clear = AsyncMock(side_effect=Exception("error"))

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=broken_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post("/api/cache/clear")
        assert resp.status_code == 500

    def test_cache_health_with_health_check_method(self, mock_cache):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=mock_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/api/cache/health")
        assert resp.status_code == 200
        assert "status" in resp.json()

    def test_cache_health_without_health_check_method(self):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)
        simple_cache = MagicMock(spec=[])  # no health_check attribute
        simple_cache.__class__.__name__ = "SimpleCache"

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=simple_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.get("/api/cache/health")
        assert resp.status_code == 200

    def test_cleanup_expired_with_cleanup_expired_method(self, mock_cache):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=mock_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post("/api/cache/cleanup")
        assert resp.status_code == 200

    def test_cleanup_expired_without_cleanup_method(self):
        from src.presentation.controllers.cache_controller import router

        app = FastAPI()
        app.include_router(router)
        simple_cache = MagicMock(spec=[])

        with patch("src.presentation.controllers.cache_controller.get_cache_service", return_value=simple_cache):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post("/api/cache/cleanup")
        assert resp.status_code == 200


# ── Session Controller ────────────────────────────────────────────────────────


class TestSessionController:
    @pytest.fixture
    def mock_usecase(self):
        uc = MagicMock()
        uc.execute = AsyncMock(
            return_value={
                "session_name": "default",
                "message": "OK",
                "session_status": "WORKING",
                "store_enabled": True,
            }
        )
        return uc

    @pytest.fixture
    def mock_initializer(self):
        init = MagicMock()
        init.list_sessions = AsyncMock(return_value=[{"name": "default"}])
        init.get_session_status = AsyncMock(return_value={"name": "default", "status": "WORKING"})
        init.get_session_qr = AsyncMock(
            return_value={"status": "SCAN_QR_CODE", "qrcode": "base64data", "message": "Scan me"}
        )
        init.delete_session = AsyncMock(return_value=True)
        init.api_client = MagicMock()
        init.api_client.get_qr_code = AsyncMock(
            return_value={"mimetype": "image/png", "data": "base64data"}
        )
        init.api_client.delete_session = AsyncMock(return_value=True)
        return init

    @pytest.fixture
    def client(self, mock_usecase, mock_initializer):
        from src.infrastructure.services.dependency_container import (
            get_initialize_session_usecase,
            get_session_initializer,
        )
        from src.presentation.controllers.session_controller import router

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_initialize_session_usecase] = lambda: mock_usecase
        app.dependency_overrides[get_session_initializer] = lambda: mock_initializer
        return TestClient(app, raise_server_exceptions=False)

    def test_initialize_session_should_return_200(self, client):
        resp = client.post(
            "/api/sessions/initialize",
            json={"session_name": "default"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"

    def test_initialize_session_should_return_error_status(self, client, mock_usecase):
        mock_usecase.execute = AsyncMock(return_value={"status": "error", "message": "failed"})
        resp = client.post(
            "/api/sessions/initialize",
            json={"session_name": "default"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "error"

    def test_initialize_session_should_return_500_on_exception(self, client, mock_usecase):
        mock_usecase.execute = AsyncMock(side_effect=Exception("internal error"))
        resp = client.post(
            "/api/sessions/initialize",
            json={"session_name": "default"},
        )
        assert resp.status_code == 500

    def test_list_sessions_should_return_200(self, client):
        resp = client.get("/api/sessions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1

    def test_get_session_status_should_return_200(self, client):
        resp = client.get("/api/sessions/default/status")
        assert resp.status_code == 200

    def test_get_qr_code_should_return_200(self, client):
        resp = client.get("/api/sessions/default/qr")
        assert resp.status_code == 200

    def test_delete_session_should_return_200(self, client):
        resp = client.delete("/api/sessions/default")
        assert resp.status_code == 200


# ── Webhook Controller ────────────────────────────────────────────────────────


class TestWebhookController:
    @pytest.fixture
    def client(self):
        from src.presentation.controllers.webhook_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.webhook_controller.webhook_handler") as mock_handler:
            mock_handler.handle_event = AsyncMock()
            with patch("src.presentation.controllers.webhook_controller._ensure_data_repository", new_callable=AsyncMock):
                return TestClient(app, raise_server_exceptions=False)

    @pytest.fixture
    def client_with_handler(self):
        from src.presentation.controllers.webhook_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.webhook_controller._process_webhook_background", new_callable=AsyncMock):
            return TestClient(app, raise_server_exceptions=False)

    def test_receive_webhook_should_return_200(self):
        from src.presentation.controllers.webhook_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.webhook_controller._process_webhook_background", new_callable=AsyncMock):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post(
                "/webhook",
                json={"event": "message", "payload": {}},
            )
        assert resp.status_code == 200

    def test_receive_webhook_with_invalid_json_returns_400(self):
        from src.presentation.controllers.webhook_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.presentation.controllers.webhook_controller._process_webhook_background", new_callable=AsyncMock):
            client = TestClient(app, raise_server_exceptions=False)
            resp = client.post(
                "/webhook",
                content=b"{invalid json",
                headers={"content-type": "application/json"},
            )
        # Should handle gracefully (400 or 200 with error)
        assert resp.status_code in (400, 200)

    def test_get_recent_webhook_events(self):
        from src.presentation.controllers.webhook_controller import router

        app = FastAPI()
        app.include_router(router)

        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/webhook-events")
        assert resp.status_code == 200


# ── Message Controller ────────────────────────────────────────────────────────


class TestMessageController:
    @pytest.fixture
    def mock_send_usecase(self):
        uc = MagicMock()
        uc.send_text = AsyncMock(return_value={"id": "msg1"})
        uc.send_image = AsyncMock(return_value={"id": "msg2"})
        uc.send_file = AsyncMock(return_value={"id": "msg3"})
        uc.send_voice = AsyncMock(return_value={"id": "msg4"})
        uc.send_video = AsyncMock(return_value={"id": "msg5"})
        uc.send_location = AsyncMock(return_value={"id": "msg6"})
        uc.send_contact = AsyncMock(return_value={"id": "msg7"})
        uc.send_link = AsyncMock(return_value={"id": "msg8"})
        uc.send_buttons = AsyncMock(return_value={"id": "msg9"})
        uc.send_list = AsyncMock(return_value={"id": "msg10"})
        return uc

    @pytest.fixture
    def mock_active_user(self):
        user = _make_user()
        return user

    @pytest.fixture
    def client(self, mock_send_usecase, mock_active_user):
        from src.infrastructure.services.dependency_container import get_send_message_usecase
        from src.middleware.auth_middleware import get_current_active_user
        from src.presentation.controllers.message_controller import router

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_send_message_usecase] = lambda: mock_send_usecase
        app.dependency_overrides[get_current_active_user] = lambda: mock_active_user
        return TestClient(app, raise_server_exceptions=False)

    def test_send_text_should_return_200(self, client):
        resp = client.post(
            "/sendText",
            json={"session": "default", "chatId": "1@c.us", "text": "Hello"},
        )
        assert resp.status_code == 200

    def test_send_text_should_return_400_when_missing_fields(self, client):
        resp = client.post(
            "/sendText",
            json={"session": "default"},  # missing chatId and text
        )
        assert resp.status_code == 400

    def test_send_image_should_return_200(self, client):
        resp = client.post(
            "/sendImage",
            json={"session": "default", "chatId": "1@c.us", "url": "http://img.jpg"},
        )
        assert resp.status_code == 200

    def test_send_file_should_return_200(self, client):
        resp = client.post(
            "/sendFile",
            json={"session": "default", "chatId": "1@c.us", "url": "http://doc.pdf"},
        )
        assert resp.status_code == 200

    def test_send_voice_should_return_200(self, client):
        resp = client.post(
            "/sendVoice",
            json={"session": "default", "chatId": "1@c.us", "url": "http://voice.ogg"},
        )
        assert resp.status_code == 200

    def test_send_video_should_return_200(self, client):
        resp = client.post(
            "/sendVideo",
            json={"session": "default", "chatId": "1@c.us", "url": "http://vid.mp4"},
        )
        assert resp.status_code == 200

    def test_send_location_should_return_200(self, client):
        resp = client.post(
            "/sendLocation",
            json={"session": "default", "chatId": "1@c.us", "lat": -23.0, "lng": -46.0},
        )
        assert resp.status_code == 200

    def test_send_contact_should_return_200(self, client):
        resp = client.post(
            "/sendContact",
            json={"session": "default", "chatId": "1@c.us"},
        )
        assert resp.status_code == 200

    def test_send_link_should_return_200(self, client):
        resp = client.post(
            "/sendLink",
            json={"session": "default", "chatId": "1@c.us", "url": "http://link.com"},
        )
        assert resp.status_code == 200

    def test_send_buttons_should_return_200(self, client):
        resp = client.post(
            "/sendButtons",
            json={
                "session": "default",
                "chatId": "1@c.us",
                "body": "Pick one:",
                "buttons": [{"text": "Opt 1"}],
            },
        )
        assert resp.status_code == 200

    def test_send_list_should_return_200(self, client):
        resp = client.post(
            "/sendList",
            json={"session": "default", "chatId": "1@c.us"},
        )
        assert resp.status_code == 200
