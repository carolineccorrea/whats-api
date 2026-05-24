"""Testes unitários abrangentes para todos os use cases."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.application.use_cases.get_all_chat_pictures import GetAllChatPicturesUseCase
from src.application.use_cases.get_chat_messages import GetChatMessagesUseCase
from src.application.use_cases.get_chat_picture import GetChatPictureUseCase
from src.application.use_cases.get_chats import GetChatsUseCase
from src.application.use_cases.get_chats_detailed import GetChatsDetailedUseCase
from src.application.use_cases.get_chats_with_messages import GetChatsWithMessagesUseCase
from src.application.use_cases.initialize_session import InitializeSessionUseCase
from src.application.use_cases.webhook_event_handler import WebhookEventHandler
from src.domain.entities.chat import Chat


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def mock_whatsapp_service():
    svc = MagicMock()
    svc.get_chats = AsyncMock(return_value=[])
    svc.get_chat_picture = AsyncMock(return_value={"chatId": "123@c.us", "picture": "base64"})
    svc.get_messages = AsyncMock(return_value=[])
    svc.get_chats_detailed = AsyncMock(return_value=[])
    svc.get_chats_with_messages = AsyncMock(
        return_value={
            "status": "success",
            "data": [],
            "pagination": {
                "page": 0,
                "page_size": 20,
                "total_chats": 0,
                "total_pages": 0,
                "has_next": False,
                "has_previous": False,
                "message_count_per_chat": 5,
            },
        }
    )
    svc.get_contact = AsyncMock(return_value={"name": "João", "pushname": "João"})
    return svc


@pytest.fixture
def mock_cache_service():
    cache = MagicMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock(return_value=None)
    return cache


@pytest.fixture
def mock_session_initializer():
    initializer = MagicMock()
    initializer.ensure_session_exists = AsyncMock(
        return_value={
            "name": "default",
            "status": "WORKING",
            "config": {"noweb": {"store": {"enabled": True}}},
        }
    )
    return initializer


@pytest.fixture
def mock_websocket_manager():
    mgr = MagicMock()
    mgr.broadcast_json = AsyncMock(return_value=None)
    return mgr


@pytest.fixture
def mock_message_service():
    svc = MagicMock()
    svc.send_text = AsyncMock(return_value={"ok": True})
    return svc


@pytest.fixture
def mock_message_cache():
    cache = MagicMock()
    cache.save_message = AsyncMock(return_value=True)
    return cache


@pytest.fixture
def mock_data_repository():
    repo = MagicMock()
    repo.upsert_single_chat = AsyncMock(return_value=None)
    return repo


# ── GetChatsUseCase ───────────────────────────────────────────────────────────


class TestGetChatsUseCase:
    @pytest.mark.asyncio
    async def test_should_return_chats_when_service_succeeds(self, mock_whatsapp_service):
        chat = Chat(id="1@c.us", name="Test")
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])

        uc = GetChatsUseCase(mock_whatsapp_service)
        result = await uc.execute(session="default")

        assert result == [chat]
        mock_whatsapp_service.get_chats.assert_awaited_once_with(
            session="default", sort_by=None, order="desc"
        )

    @pytest.mark.asyncio
    async def test_should_return_empty_list_when_no_chats(self, mock_whatsapp_service):
        uc = GetChatsUseCase(mock_whatsapp_service)
        result = await uc.execute()

        assert result == []

    @pytest.mark.asyncio
    async def test_should_pass_sort_params(self, mock_whatsapp_service):
        uc = GetChatsUseCase(mock_whatsapp_service)
        await uc.execute(session="s1", sort_by="timestamp", order="asc")

        mock_whatsapp_service.get_chats.assert_awaited_once_with(
            session="s1", sort_by="timestamp", order="asc"
        )

    @pytest.mark.asyncio
    async def test_should_propagate_exception(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chats = AsyncMock(side_effect=RuntimeError("Service error"))
        uc = GetChatsUseCase(mock_whatsapp_service)

        with pytest.raises(RuntimeError, match="Service error"):
            await uc.execute()


# ── GetChatMessagesUseCase ────────────────────────────────────────────────────


class TestGetChatMessagesUseCase:
    @pytest.mark.asyncio
    async def test_should_return_messages_when_service_succeeds(self, mock_whatsapp_service):
        msgs = [
            {"id": "m1", "timestamp": 200, "fromMe": False, "body": "hi"},
            {"id": "m2", "timestamp": 100, "fromMe": True, "body": "hey"},
        ]
        mock_whatsapp_service.get_messages = AsyncMock(return_value=msgs)

        uc = GetChatMessagesUseCase(mock_whatsapp_service)
        result = await uc.execute(session="default", chat_id="1@c.us", limit=50)

        assert result == msgs
        mock_whatsapp_service.get_messages.assert_awaited_once_with(
            session="default", chat_id="1@c.us", limit=50
        )

    @pytest.mark.asyncio
    async def test_should_use_default_limit(self, mock_whatsapp_service):
        mock_whatsapp_service.get_messages = AsyncMock(return_value=[])
        uc = GetChatMessagesUseCase(mock_whatsapp_service)
        await uc.execute(session="s", chat_id="c")

        mock_whatsapp_service.get_messages.assert_awaited_once_with(
            session="s", chat_id="c", limit=100
        )

    @pytest.mark.asyncio
    async def test_should_log_first_and_last_message_timestamps(self, mock_whatsapp_service):
        msgs = [{"id": "m1", "timestamp": 200}, {"id": "m2", "timestamp": 100}]
        mock_whatsapp_service.get_messages = AsyncMock(return_value=msgs)

        uc = GetChatMessagesUseCase(mock_whatsapp_service)
        result = await uc.execute(session="s", chat_id="c")

        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_should_propagate_exception(self, mock_whatsapp_service):
        mock_whatsapp_service.get_messages = AsyncMock(side_effect=ValueError("bad"))
        uc = GetChatMessagesUseCase(mock_whatsapp_service)

        with pytest.raises(ValueError):
            await uc.execute("s", "c")


# ── GetChatPictureUseCase ─────────────────────────────────────────────────────


class TestGetChatPictureUseCase:
    @pytest.mark.asyncio
    async def test_should_return_picture_when_available(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chat_picture = AsyncMock(
            return_value={"chatId": "1@c.us", "picture": "abc123"}
        )
        uc = GetChatPictureUseCase(mock_whatsapp_service)
        result = await uc.execute(session="default", chat_id="1@c.us")

        assert result["picture"] == "abc123"

    @pytest.mark.asyncio
    async def test_should_return_no_picture_when_not_found(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chat_picture = AsyncMock(
            return_value={"chatId": "1@c.us", "error": "Not found"}
        )
        uc = GetChatPictureUseCase(mock_whatsapp_service)
        result = await uc.execute(session="default", chat_id="1@c.us")

        assert "error" in result
        assert "picture" not in result

    @pytest.mark.asyncio
    async def test_should_propagate_exception(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chat_picture = AsyncMock(side_effect=Exception("fail"))
        uc = GetChatPictureUseCase(mock_whatsapp_service)

        with pytest.raises(Exception, match="fail"):
            await uc.execute("s", "c")


# ── GetChatsDetailedUseCase ───────────────────────────────────────────────────


class TestGetChatsDetailedUseCase:
    @pytest.mark.asyncio
    async def test_should_return_chats_when_service_succeeds(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chats_detailed = AsyncMock(
            return_value=[{"id": "1@c.us", "name": "Test"}]
        )
        uc = GetChatsDetailedUseCase(mock_whatsapp_service)
        result = await uc.execute(session="default", sort_by="smart", order="desc")

        assert len(result) == 1
        mock_whatsapp_service.get_chats_detailed.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_use_defaults(self, mock_whatsapp_service):
        uc = GetChatsDetailedUseCase(mock_whatsapp_service)
        await uc.execute()

        mock_whatsapp_service.get_chats_detailed.assert_awaited_once_with(
            session="default", sort_by="smart", order="desc"
        )

    @pytest.mark.asyncio
    async def test_should_propagate_exception(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chats_detailed = AsyncMock(side_effect=RuntimeError("err"))
        uc = GetChatsDetailedUseCase(mock_whatsapp_service)

        with pytest.raises(RuntimeError):
            await uc.execute()


# ── InitializeSessionUseCase ──────────────────────────────────────────────────


class TestInitializeSessionUseCase:
    @pytest.mark.asyncio
    async def test_should_return_success_when_session_initialized(
        self, mock_session_initializer
    ):
        uc = InitializeSessionUseCase(mock_session_initializer)
        result = await uc.execute("default")

        assert result["status"] == "success"
        assert result["session_name"] == "default"
        assert "session_status" in result

    @pytest.mark.asyncio
    async def test_should_return_error_when_initializer_returns_none(
        self, mock_session_initializer
    ):
        mock_session_initializer.ensure_session_exists = AsyncMock(return_value=None)
        uc = InitializeSessionUseCase(mock_session_initializer)
        result = await uc.execute("default")

        assert result["status"] == "error"
        assert "Falha" in result["message"]

    @pytest.mark.asyncio
    async def test_should_return_error_when_exception_occurs(
        self, mock_session_initializer
    ):
        mock_session_initializer.ensure_session_exists = AsyncMock(
            side_effect=Exception("Connection refused")
        )
        uc = InitializeSessionUseCase(mock_session_initializer)
        result = await uc.execute("default")

        assert result["status"] == "error"
        assert "Connection refused" in result["message"]

    @pytest.mark.asyncio
    async def test_should_include_store_enabled_from_config(self, mock_session_initializer):
        mock_session_initializer.ensure_session_exists = AsyncMock(
            return_value={
                "name": "default",
                "status": "WORKING",
                "config": {"noweb": {"store": {"enabled": True}}},
            }
        )
        uc = InitializeSessionUseCase(mock_session_initializer)
        result = await uc.execute("default")

        assert result["store_enabled"] is True

    @pytest.mark.asyncio
    async def test_should_pass_custom_config(self, mock_session_initializer):
        uc = InitializeSessionUseCase(mock_session_initializer)
        config = {"custom": "value"}
        await uc.execute("sess", config=config)

        mock_session_initializer.ensure_session_exists.assert_awaited_once_with("sess", config)


# ── WebhookEventHandler ───────────────────────────────────────────────────────


class TestWebhookEventHandler:
    @pytest.fixture
    def handler(
        self, mock_message_service, mock_websocket_manager, mock_message_cache, mock_data_repository
    ):
        return WebhookEventHandler(
            message_service=mock_message_service,
            websocket_manager=mock_websocket_manager,
            message_cache=mock_message_cache,
            data_repository=mock_data_repository,
        )

    @pytest.mark.asyncio
    async def test_should_handle_message_event(self, handler, mock_websocket_manager):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
                "hasMedia": False,
                "type": "chat",
            },
        }
        result = await handler.handle_event(event)

        assert result["status"] == "ok"
        mock_websocket_manager.broadcast_json.assert_awaited_once_with(event)

    @pytest.mark.asyncio
    async def test_should_handle_message_status_event(self, handler, mock_websocket_manager):
        event = {
            "event": "message.status",
            "session": "default",
            "payload": {"id": "msg1", "status": "read"},
        }
        result = await handler.handle_event(event)

        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_session_status_event(self, handler):
        event = {
            "event": "session.status",
            "session": "default",
            "payload": {"status": "WORKING"},
        }
        result = await handler.handle_event(event)

        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_unknown_event(self, handler):
        event = {
            "event": "unknown.type",
            "session": "default",
            "payload": {},
        }
        result = await handler.handle_event(event)

        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_return_error_on_exception(self, handler, mock_websocket_manager):
        mock_websocket_manager.broadcast_json = AsyncMock(side_effect=Exception("ws error"))
        event = {"event": "message", "session": "default", "payload": {}}
        result = await handler.handle_event(event)

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_should_save_to_redis_when_cache_available(
        self, handler, mock_message_cache
    ):
        event = {
            "event": "message",
            "session": "default",
            "company_id": "company1",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
                "hasMedia": False,
                "type": "chat",
            },
        }
        await handler.handle_event(event)

        mock_message_cache.save_message.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_skip_redis_when_no_chat_id(self, handler, mock_message_cache):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
            },
        }
        await handler.handle_event(event)

        mock_message_cache.save_message.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_should_handle_message_from_me(self, handler):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "me@c.us",
                "id": "msg1",
                "body": "sent",
                "fromMe": True,
                "timestamp": 1000,
                "type": "chat",
            },
        }
        result = await handler.handle_event(event)

        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_persist_chat_to_mongodb(
        self, handler, mock_data_repository
    ):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
                "hasMedia": False,
                "type": "chat",
            },
        }
        await handler.handle_event(event)

        mock_data_repository.upsert_single_chat.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_skip_mongodb_for_status_broadcast(
        self, handler, mock_data_repository
    ):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "status@broadcast",
                "from": "status@broadcast",
                "id": "msg1",
                "body": "",
                "fromMe": False,
                "timestamp": 1000,
            },
        }
        await handler.handle_event(event)

        mock_data_repository.upsert_single_chat.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_should_handle_mongodb_error_gracefully(
        self, handler, mock_data_repository
    ):
        mock_data_repository.upsert_single_chat = AsyncMock(side_effect=Exception("mongo error"))
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
                "hasMedia": False,
                "type": "chat",
            },
        }
        result = await handler.handle_event(event)

        # should still succeed despite MongoDB error
        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_work_without_optional_dependencies(
        self, mock_message_service, mock_websocket_manager
    ):
        handler = WebhookEventHandler(
            message_service=mock_message_service,
            websocket_manager=mock_websocket_manager,
        )
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
            },
        }
        result = await handler.handle_event(event)
        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_message_status_various_statuses(self, handler):
        for status_val in ["pending", "sent", "received", "read", "play", "error"]:
            event = {
                "event": "message.status",
                "session": "default",
                "payload": {"id": "msg1", "status": status_val},
            }
            result = await handler.handle_event(event)
            assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_session_status_various_statuses(self, handler):
        for status_val in ["STARTING", "WORKING", "READY", "FAILED", "STOPPED"]:
            event = {
                "event": "session.status",
                "session": "default",
                "payload": {"status": status_val},
            }
            result = await handler.handle_event(event)
            assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_use_fallback_status_from_event_data(self, handler):
        event = {
            "event": "message.status",
            "session": "default",
            "status": "read",  # fallback field
            "payload": {"id": "msg1"},  # no status in payload
        }
        result = await handler.handle_event(event)
        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_message_with_notify_name(self, handler, mock_data_repository):
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hello",
                "fromMe": False,
                "timestamp": 1000,
                "_data": {"notifyName": "João"},
                "hasMedia": True,
                "type": "image",
            },
        }
        result = await handler.handle_event(event)
        assert result["status"] == "ok"

    @pytest.mark.asyncio
    async def test_should_handle_message_exception_gracefully(self, handler, mock_message_cache):
        mock_message_cache.save_message = AsyncMock(side_effect=Exception("redis error"))
        event = {
            "event": "message",
            "session": "default",
            "payload": {
                "chatId": "123@c.us",
                "from": "123@c.us",
                "id": "msg1",
                "body": "Hi",
                "fromMe": False,
                "timestamp": 1000,
            },
        }
        result = await handler.handle_event(event)
        # should succeed (outer broadcast happens)
        assert result["status"] == "ok"


# ── GetAllChatPicturesUseCase ─────────────────────────────────────────────────


class TestGetAllChatPicturesUseCase:
    @pytest.mark.asyncio
    async def test_should_return_empty_when_no_chats(
        self, mock_whatsapp_service, mock_cache_service
    ):
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[])
        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute(session="default")

        assert result == []

    @pytest.mark.asyncio
    async def test_should_return_pictures_from_cache(
        self, mock_whatsapp_service, mock_cache_service
    ):
        chat = Chat(id="123@c.us", name="Test")
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])
        mock_cache_service.get = AsyncMock(return_value="cached_pic")

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute(session="default")

        assert len(result) == 1
        assert result[0]["picture"] == "cached_pic"

    @pytest.mark.asyncio
    async def test_should_fetch_pictures_when_not_cached(
        self, mock_whatsapp_service, mock_cache_service
    ):
        chat = Chat(id="123@c.us", name="Test")
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])
        mock_cache_service.get = AsyncMock(return_value=None)
        mock_whatsapp_service.get_chat_picture = AsyncMock(
            return_value={"chatId": "123@c.us", "picture": "fresh_pic"}
        )

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute(session="default")

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_should_return_error_result_when_picture_fetch_fails(
        self, mock_whatsapp_service, mock_cache_service
    ):
        chat = Chat(id="123@c.us", name="Test")
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])
        mock_cache_service.get = AsyncMock(return_value=None)
        mock_whatsapp_service.get_chat_picture = AsyncMock(
            side_effect=Exception("API error")
        )

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute(session="default")

        assert len(result) == 1
        assert "error" in result[0]

    @pytest.mark.asyncio
    async def test_should_return_error_when_picture_has_error_field(
        self, mock_whatsapp_service, mock_cache_service
    ):
        chat = Chat(id="123@c.us", name="Test")
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])
        mock_cache_service.get = AsyncMock(return_value=None)
        mock_whatsapp_service.get_chat_picture = AsyncMock(
            return_value={"chatId": "123@c.us", "error": "No picture"}
        )

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute(session="default")

        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_should_parse_json_chat_id(
        self, mock_whatsapp_service, mock_cache_service
    ):
        # chat.id is a JSON-like string
        chat = MagicMock()
        chat.id = '{"_serialized": "999@c.us"}'
        mock_whatsapp_service.get_chats = AsyncMock(return_value=[chat])
        mock_cache_service.get = AsyncMock(return_value="pic")

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        result = await uc.execute()

        assert len(result) == 1
        assert result[0]["chatId"] == "999@c.us"

    @pytest.mark.asyncio
    async def test_should_propagate_exception_on_get_chats_error(
        self, mock_whatsapp_service, mock_cache_service
    ):
        mock_whatsapp_service.get_chats = AsyncMock(side_effect=RuntimeError("WAHA down"))

        uc = GetAllChatPicturesUseCase(mock_whatsapp_service, mock_cache_service)
        with pytest.raises(RuntimeError, match="WAHA down"):
            await uc.execute()


# ── GetChatsWithMessagesUseCase ───────────────────────────────────────────────


class TestGetChatsWithMessagesUseCase:
    @pytest.mark.asyncio
    async def test_should_return_success_with_empty_data(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc.execute()

        assert result["status"] == "success"
        assert result["data"] == []

    @pytest.mark.asyncio
    async def test_should_enrich_chat_data(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chats_with_messages = AsyncMock(
            return_value={
                "status": "success",
                "data": [
                    {
                        "chat": {"id": "123@c.us", "name": "Test"},
                        "lastMessages": [
                            {"id": "m1", "timestamp": 100, "fromMe": False, "body": "hi"},
                        ],
                    }
                ],
                "pagination": {
                    "page": 0,
                    "page_size": 20,
                    "total_chats": 1,
                    "total_pages": 1,
                    "has_next": False,
                    "has_previous": False,
                    "message_count_per_chat": 5,
                },
            }
        )
        mock_whatsapp_service.get_contact = AsyncMock(return_value={"name": "João"})

        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc.execute()

        assert result["status"] == "success"
        assert len(result["data"]) == 1
        item = result["data"][0]
        assert "lastMessages" in item
        assert "messageStats" in item

    @pytest.mark.asyncio
    async def test_should_return_error_result_when_service_returns_error(
        self, mock_whatsapp_service
    ):
        mock_whatsapp_service.get_chats_with_messages = AsyncMock(
            return_value={"status": "error", "error": "WAHA error"}
        )

        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc.execute()

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_should_propagate_exception(self, mock_whatsapp_service):
        mock_whatsapp_service.get_chats_with_messages = AsyncMock(
            side_effect=RuntimeError("boom")
        )
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)

        with pytest.raises(RuntimeError):
            await uc.execute()

    def test_normalize_contact_id_should_replace_whatsapp_net(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = uc._normalize_contact_id("5521@s.whatsapp.net")
        assert result == "5521@c.us"

    def test_normalize_contact_id_should_leave_group_unchanged(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = uc._normalize_contact_id("12345@g.us")
        assert result == "12345@g.us"

    def test_normalize_contact_id_should_leave_c_us_unchanged(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = uc._normalize_contact_id("12345@c.us")
        assert result == "12345@c.us"

    def test_extract_last_received_message_should_return_none_for_empty(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        assert uc._extract_last_received_message([]) is None
        assert uc._extract_last_received_message(None) is None
        assert uc._extract_last_received_message("not-a-list") is None

    def test_extract_last_received_message_should_find_first_received(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msgs = [
            {"id": "m1", "fromMe": True, "body": "sent", "timestamp": 200},
            {"id": "m2", "fromMe": False, "body": "received", "timestamp": 100},
        ]
        result = uc._extract_last_received_message(msgs)
        assert result is not None
        assert result["id"] == "m2"

    def test_extract_last_received_message_should_return_none_if_all_sent(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msgs = [{"id": "m1", "fromMe": True, "body": "sent", "timestamp": 100}]
        result = uc._extract_last_received_message(msgs)
        assert result is None

    def test_clean_message_should_keep_essential_fields(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msg = {
            "id": "m1",
            "timestamp": 100,
            "from": "123@c.us",
            "fromMe": False,
            "body": "hello",
            "hasMedia": False,
            "source": "android",
            "ack": 3,
            "ackName": "READ",
            "_data": {"internal": "data"},
        }
        result = uc._clean_message(msg)
        assert result["id"] == "m1"
        assert result["body"] == "hello"
        assert "_data" not in result
        assert "ack" in result

    def test_clean_message_should_include_media_when_available(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msg = {
            "id": "m1",
            "timestamp": 100,
            "hasMedia": True,
            "media": {"url": "http://x.com/img.jpg", "mimetype": "image/jpeg", "filename": "img.jpg"},
        }
        result = uc._clean_message(msg)
        assert "media" in result
        assert result["media"]["url"] == "http://x.com/img.jpg"

    def test_clean_message_should_set_media_none_when_has_media_but_no_url(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msg = {"id": "m1", "timestamp": 100, "hasMedia": True}
        result = uc._clean_message(msg)
        assert result["media"] is None

    def test_clean_message_should_exclude_media_with_error(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        msg = {
            "id": "m1",
            "timestamp": 100,
            "hasMedia": True,
            "media": {"error": "not available"},
        }
        result = uc._clean_message(msg)
        assert result["media"] is None

    def test_enrich_chat_data_should_set_contact_name(self, mock_whatsapp_service):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        chat_data = {"id": "123@c.us", "name": "Unknown"}
        messages = [
            {"id": "m1", "timestamp": 100, "fromMe": False, "body": "hi"},
        ]
        result = uc._enrich_chat_data(chat_data, messages, contact_name="João Silva")

        assert result["chat"]["name"] == "João Silva"
        assert result["messageStats"]["total"] == 1
        assert result["messageStats"]["receivedCount"] == 1
        assert result["messageStats"]["sentCount"] == 0

    def test_enrich_chat_data_should_not_override_name_when_contact_is_unknown(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        chat_data = {"id": "123@c.us", "name": "My Chat"}
        result = uc._enrich_chat_data(chat_data, [], contact_name="Unknown")

        assert result["chat"]["name"] == "My Chat"

    @pytest.mark.asyncio
    async def test_fetch_contact_names_should_return_empty_for_empty_ids(
        self, mock_whatsapp_service
    ):
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc._fetch_contact_names("s", [])
        assert result == {}

    @pytest.mark.asyncio
    async def test_fetch_contact_names_should_handle_exceptions(
        self, mock_whatsapp_service
    ):
        mock_whatsapp_service.get_contact = AsyncMock(side_effect=Exception("error"))
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc._fetch_contact_names("s", ["123@c.us"])

        assert result["123@c.us"] is None

    @pytest.mark.asyncio
    async def test_fetch_contact_names_should_use_pushname_fallback(
        self, mock_whatsapp_service
    ):
        mock_whatsapp_service.get_contact = AsyncMock(
            return_value={"pushname": "PushName", "name": None}
        )
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc._fetch_contact_names("s", ["123@c.us"])

        assert result["123@c.us"] == "PushName"

    @pytest.mark.asyncio
    async def test_fetch_contact_names_should_return_none_for_non_dict_response(
        self, mock_whatsapp_service
    ):
        mock_whatsapp_service.get_contact = AsyncMock(return_value="not-a-dict")
        uc = GetChatsWithMessagesUseCase(mock_whatsapp_service)
        result = await uc._fetch_contact_names("s", ["123@c.us"])

        assert result["123@c.us"] is None
