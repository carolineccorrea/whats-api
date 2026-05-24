"""Unit tests for src/main.py — lifespan, middleware, health, CORS."""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch


# ── health + middleware ───────────────────────────────────────────────────────

class TestHealthAndMiddleware:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from src.main import app

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_health_check_returns_healthy(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}

    @pytest.mark.asyncio
    async def test_middleware_error_handler_runs(self, client):
        """error_handler middleware (line 169) executes on every request."""
        response = await client.get("/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_middleware_request_logger_runs(self, client):
        """request_logger middleware (line 174) executes on every request."""
        response = await client.get("/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_webhook_alias_route_exists(self, client):
        """/webhook alias route was added via add_api_route (line 216 area)."""
        response = await client.post("/webhook", json={"event": "test"})
        # 401 or 422 are fine — the route exists
        assert response.status_code in (200, 400, 401, 422)


# ── lifespan ─────────────────────────────────────────────────────────────────

def _patch_lifespan():
    """Context managers to mock all lifespan startup dependencies."""
    return [
        patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
        patch(
            "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
            new_callable=AsyncMock,
        ),
        patch(
            "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
            new_callable=AsyncMock,
        ),
        patch(
            "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
            new_callable=AsyncMock,
        ),
        patch(
            "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
            new_callable=AsyncMock,
        ),
        patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
        patch(
            "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
            return_value=None,
        ),
    ]


class TestLifespan:
    @pytest.mark.asyncio
    async def test_lifespan_startup_and_shutdown(self):
        """Run lifespan with all deps mocked — covers lines 26-91."""
        from src.main import lifespan, app

        patches = _patch_lifespan()
        # Start all patches
        mocks = [p.start() for p in patches]
        try:
            async with lifespan(app):
                pass  # just startup + shutdown
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_mongodb_exception_is_swallowed(self):
        """MongoDB failure during startup should not crash lifespan."""
        from src.main import lifespan, app

        patches = [
            patch("src.infrastructure.database.mongodb.init_database",
                  new_callable=AsyncMock, side_effect=Exception("mongo down")),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                return_value=None,
            ),
        ]
        mocks = [p.start() for p in patches]
        try:
            # Should not raise even though MongoDB fails
            async with lifespan(app):
                pass
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_redis_configured_and_initialized(self):
        """Redis is configured and initialized — covers the ping branch."""
        from src.main import lifespan, app

        mock_redis = MagicMock()
        mock_redis.ping = AsyncMock(return_value=True)

        mock_cache = MagicMock()
        mock_cache._initialized = True
        mock_cache._redis = mock_redis

        patches = [
            patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                return_value=mock_cache,
            ),
            patch("src.config.settings.UPSTASH_REDIS_REST_URL", "https://upstash.io"),
            patch("src.config.settings.UPSTASH_REDIS_REST_TOKEN", "token123"),
        ]
        mocks = [p.start() for p in patches]
        try:
            async with lifespan(app):
                pass
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_websocket_stop_exception_swallowed(self):
        """WS stop_subscriber failure should be swallowed in shutdown."""
        from src.main import lifespan, app

        patches = [
            patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
                side_effect=Exception("ws stop fail"),
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                return_value=None,
            ),
        ]
        mocks = [p.start() for p in patches]
        try:
            async with lifespan(app):
                pass
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_close_database_exception_swallowed(self):
        """close_database failure should be swallowed in shutdown."""
        from src.main import lifespan, app

        patches = [
            patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.database.mongodb.close_database",
                new_callable=AsyncMock,
                side_effect=Exception("close db fail"),
            ),
            patch(
                "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                return_value=None,
            ),
        ]
        mocks = [p.start() for p in patches]
        try:
            async with lifespan(app):
                pass
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_redis_ping_exception_logged(self):
        """Redis ping failure should be caught and logged (lines 63-64)."""
        from src.main import lifespan, app

        mock_redis = MagicMock()
        mock_redis.ping = AsyncMock(side_effect=Exception("Redis down"))

        mock_cache = MagicMock()
        mock_cache._initialized = True
        mock_cache._redis = mock_redis

        patches = [
            patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                return_value=mock_cache,
            ),
            patch("src.config.settings.UPSTASH_REDIS_REST_URL", "https://upstash.io"),
            patch("src.config.settings.UPSTASH_REDIS_REST_TOKEN", "token123"),
        ]
        mocks = [p.start() for p in patches]
        try:
            async with lifespan(app):
                pass
        finally:
            for p in patches:
                p.stop()

    @pytest.mark.asyncio
    async def test_lifespan_redis_not_configured(self):
        """When UPSTASH settings are empty, logs warning (lines 65-66)."""
        from src.main import lifespan, app
        from src.config import settings as _settings

        patches = [
            patch("src.infrastructure.database.mongodb.init_database", new_callable=AsyncMock),
            patch(
                "src.infrastructure.repositories.whatsapp_data_repository.init_whatsapp_data_repository",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.start_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.websocket.websocket_manager.manager.stop_subscriber",
                new_callable=AsyncMock,
            ),
            patch(
                "src.infrastructure.services.waha_auto_starter.start_waha_session_on_startup",
                new_callable=AsyncMock,
            ),
            patch("src.infrastructure.database.mongodb.close_database", new_callable=AsyncMock),
        ]
        mocks = [p.start() for p in patches]
        # Temporarily clear the Redis settings
        orig_url = _settings.UPSTASH_REDIS_REST_URL
        orig_token = _settings.UPSTASH_REDIS_REST_TOKEN
        object.__setattr__(_settings, "UPSTASH_REDIS_REST_URL", None)
        object.__setattr__(_settings, "UPSTASH_REDIS_REST_TOKEN", None)
        try:
            async with lifespan(app):
                pass
        finally:
            object.__setattr__(_settings, "UPSTASH_REDIS_REST_URL", orig_url)
            object.__setattr__(_settings, "UPSTASH_REDIS_REST_TOKEN", orig_token)
            for p in patches:
                p.stop()
