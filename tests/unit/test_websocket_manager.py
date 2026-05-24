"""Testes unitários para WebSocketManager."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from starlette.websockets import WebSocketState

from src.infrastructure.websocket.websocket_manager import WebSocketManager


def _make_ws(connected=True):
    ws = MagicMock()
    ws.accept = AsyncMock()
    ws.send_json = AsyncMock()
    ws.client_state = WebSocketState.CONNECTED if connected else WebSocketState.DISCONNECTED
    return ws


class TestConnect:
    @pytest.mark.asyncio
    async def test_should_accept_and_add_connection(self):
        mgr = WebSocketManager()
        ws = _make_ws()

        await mgr.connect(ws)

        ws.accept.assert_awaited_once()
        assert ws in mgr.active_connections

    @pytest.mark.asyncio
    async def test_should_reraise_when_accept_fails(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        ws.accept = AsyncMock(side_effect=Exception("accept failed"))

        with pytest.raises(Exception, match="accept failed"):
            await mgr.connect(ws)


class TestDisconnect:
    def test_should_remove_connection(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        mgr.active_connections.add(ws)
        mgr._connection_times[ws] = MagicMock()

        mgr.disconnect(ws)

        assert ws not in mgr.active_connections
        assert ws not in mgr._connection_times

    def test_should_not_raise_when_disconnecting_unknown_ws(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        # Should not raise even if ws not in active_connections
        mgr.disconnect(ws)


class TestGetStats:
    def test_should_return_stats_dict(self):
        mgr = WebSocketManager()
        stats = mgr.get_stats()

        assert "active_connections" in stats
        assert "event_handler_types" in stats
        assert "redis_enabled" in stats
        assert stats["active_connections"] == 0

    def test_should_count_active_connections_correctly(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        mgr.active_connections.add(ws)

        stats = mgr.get_stats()
        assert stats["active_connections"] == 1


class TestGetConnectionCount:
    def test_should_return_zero_initially(self):
        mgr = WebSocketManager()
        assert mgr.get_connection_count() == 0

    def test_should_return_correct_count(self):
        mgr = WebSocketManager()
        mgr.active_connections.add(_make_ws())
        mgr.active_connections.add(_make_ws())
        assert mgr.get_connection_count() == 2


class TestRegisterEventHandler:
    def test_should_register_handler_for_event_type(self):
        mgr = WebSocketManager()
        handler = AsyncMock()
        mgr.register_event_handler("message", handler)

        assert "message" in mgr.event_handlers
        assert handler in mgr.event_handlers["message"]

    def test_should_register_multiple_handlers(self):
        mgr = WebSocketManager()
        h1 = AsyncMock()
        h2 = AsyncMock()
        mgr.register_event_handler("message", h1)
        mgr.register_event_handler("message", h2)

        assert len(mgr.event_handlers["message"]) == 2


class TestLocalBroadcast:
    @pytest.mark.asyncio
    async def test_should_broadcast_to_connected_clients(self):
        mgr = WebSocketManager()
        ws1 = _make_ws()
        ws2 = _make_ws()
        mgr.active_connections.add(ws1)
        mgr.active_connections.add(ws2)

        data = {"event": "test", "payload": "hello"}
        await mgr._local_broadcast(data)

        ws1.send_json.assert_awaited_once_with(data)
        ws2.send_json.assert_awaited_once_with(data)

    @pytest.mark.asyncio
    async def test_should_skip_when_no_connections(self):
        mgr = WebSocketManager()
        # Should not raise, just return quickly
        await mgr._local_broadcast({"event": "test"})

    @pytest.mark.asyncio
    async def test_should_call_event_handlers(self):
        mgr = WebSocketManager()
        handler = AsyncMock()
        mgr.register_event_handler("custom_event", handler)
        ws = _make_ws()
        mgr.active_connections.add(ws)

        await mgr._local_broadcast({"event": "custom_event", "payload": "data"})
        handler.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_handle_event_handler_exception(self):
        mgr = WebSocketManager()
        handler = AsyncMock(side_effect=Exception("handler error"))
        mgr.register_event_handler("test", handler)
        ws = _make_ws()
        mgr.active_connections.add(ws)

        # Should not raise
        await mgr._local_broadcast({"event": "test"})

    @pytest.mark.asyncio
    async def test_should_remove_disconnected_clients(self):
        mgr = WebSocketManager()
        ws = _make_ws(connected=False)
        mgr.active_connections.add(ws)

        await mgr._local_broadcast({"event": "test"})

        # Disconnected ws should have been removed
        assert ws not in mgr.active_connections


class TestSendToClient:
    @pytest.mark.asyncio
    async def test_should_send_to_client_successfully(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        disconnected = set()

        await mgr._send_to_client(ws, {"event": "test"}, disconnected)

        ws.send_json.assert_awaited_once()
        assert ws not in disconnected

    @pytest.mark.asyncio
    async def test_should_mark_as_disconnected_on_exception(self):
        mgr = WebSocketManager()
        ws = _make_ws()
        ws.send_json = AsyncMock(side_effect=Exception("send failed"))
        disconnected = set()

        await mgr._send_to_client(ws, {"event": "test"}, disconnected)

        assert ws in disconnected

    @pytest.mark.asyncio
    async def test_should_mark_as_disconnected_on_timeout(self):
        mgr = WebSocketManager()
        ws = _make_ws()

        async def slow_send(data):
            await asyncio.sleep(100)

        ws.send_json = slow_send
        disconnected = set()

        await mgr._send_to_client(ws, {"event": "test"}, disconnected)

        assert ws in disconnected


class TestBroadcastJson:
    @pytest.mark.asyncio
    async def test_should_use_local_broadcast_when_no_redis(self):
        mgr = WebSocketManager()
        mgr._redis_pub = None

        with patch.object(mgr, "_local_broadcast", new_callable=AsyncMock) as mock_lb:
            await mgr.broadcast_json({"event": "test"})
            mock_lb.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_publish_to_redis_when_available(self):
        mgr = WebSocketManager()
        mock_redis = AsyncMock()
        mock_redis.publish = AsyncMock()
        mgr._redis_pub = mock_redis

        with patch.object(mgr, "_get_redis_publisher", new_callable=AsyncMock, return_value=mock_redis):
            await mgr.broadcast_json({"event": "test"})
            mock_redis.publish.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_fallback_to_local_when_redis_publish_fails(self):
        mgr = WebSocketManager()
        mock_redis = AsyncMock()
        mock_redis.publish = AsyncMock(side_effect=Exception("redis error"))
        mgr._redis_pub = mock_redis

        with patch.object(mgr, "_get_redis_publisher", new_callable=AsyncMock, return_value=mock_redis), \
             patch.object(mgr, "_local_broadcast", new_callable=AsyncMock) as mock_lb:
            await mgr.broadcast_json({"event": "test"})
            mock_lb.assert_awaited_once()


class TestStopSubscriber:
    @pytest.mark.asyncio
    async def test_should_cancel_task_and_close_connections(self):
        mgr = WebSocketManager()

        # Create a real task that can be cancelled
        async def _noop():
            await asyncio.sleep(100)

        loop = asyncio.get_event_loop()
        task = loop.create_task(_noop())

        mgr._subscriber_task = task
        mgr._redis_sub = AsyncMock()
        mgr._redis_sub.aclose = AsyncMock()
        mgr._redis_pub = AsyncMock()
        mgr._redis_pub.aclose = AsyncMock()

        await mgr.stop_subscriber()

        assert task.cancelled() or task.done()

    @pytest.mark.asyncio
    async def test_should_not_raise_when_no_task(self):
        mgr = WebSocketManager()
        mgr._subscriber_task = None
        mgr._redis_sub = None
        mgr._redis_pub = None

        await mgr.stop_subscriber()


class TestStartSubscriber:
    @pytest.mark.asyncio
    async def test_should_skip_when_no_redis_url(self):
        mgr = WebSocketManager()

        with patch.dict("os.environ", {"REDIS_URL": ""}):
            await mgr.start_subscriber()

        assert mgr._subscriber_task is None

    @pytest.mark.asyncio
    async def test_should_create_task_when_redis_available(self):
        mgr = WebSocketManager()

        mock_redis_cls = MagicMock()
        mock_redis_inst = AsyncMock()
        mock_redis_cls.from_url = MagicMock(return_value=mock_redis_inst)

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}), \
             patch.dict("sys.modules", {"redis": MagicMock(), "redis.asyncio": mock_redis_cls}):
            with patch("asyncio.create_task") as mock_create_task:
                mock_task = MagicMock()
                mock_create_task.return_value = mock_task

                await mgr.start_subscriber()

                mock_create_task.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_handle_redis_import_error(self):
        mgr = WebSocketManager()

        import builtins
        real_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "redis.asyncio":
                raise ImportError("no redis")
            return real_import(name, *args, **kwargs)

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}), \
             patch("builtins.__import__", side_effect=mock_import):
            # Should not raise
            await mgr.start_subscriber()


class TestGetRedisPublisher:
    @pytest.mark.asyncio
    async def test_should_return_existing_publisher(self):
        mgr = WebSocketManager()
        mock_redis = MagicMock()
        mgr._redis_pub = mock_redis

        result = await mgr._get_redis_publisher()
        assert result is mock_redis

    @pytest.mark.asyncio
    async def test_should_return_none_when_no_redis_url(self):
        mgr = WebSocketManager()
        mgr._redis_pub = None

        with patch.dict("os.environ", {"REDIS_URL": ""}):
            result = await mgr._get_redis_publisher()
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_redis_connection_fails(self):
        mgr = WebSocketManager()
        mgr._redis_pub = None

        mock_redis_cls = MagicMock()
        mock_redis_inst = AsyncMock()
        mock_redis_inst.ping = AsyncMock(side_effect=Exception("connection refused"))
        mock_redis_cls.from_url = MagicMock(return_value=mock_redis_inst)

        with patch.dict("os.environ", {"REDIS_URL": "redis://localhost:6379"}), \
             patch.dict("sys.modules", {"redis": MagicMock(), "redis.asyncio": mock_redis_cls}):
            result = await mgr._get_redis_publisher()

        assert result is None
