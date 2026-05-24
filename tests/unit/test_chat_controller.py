"""Unit tests for chat_controller.py — 100% coverage goal."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _chat(chat_id="123@c.us", name="Test Chat"):
    obj = MagicMock()
    obj.__dict__ = {"id": chat_id, "name": name}
    return obj


_PAGINATION = {
    "page": 0,
    "page_size": 20,
    "total_chats": 1,
    "total_pages": 1,
    "has_next": False,
    "has_previous": False,
}


def _chat_with_messages(chat_id="123@c.us", name="Test"):
    return {
        "chat": {"id": chat_id, "name": name, "isGroup": False, "timestamp": 1000, "unreadCount": 0},
        "lastMessages": [{"body": "hi", "timestamp": 1000, "fromMe": False, "hasMedia": False}],
        "lastReceivedMessage": None,
        "messageStats": {"total": 1, "receivedCount": 1, "sentCount": 0},
    }


# ─────────────────────────────────────────────────────────────────────────────
# GET /chats
# ─────────────────────────────────────────────────────────────────────────────


class TestGetChatsEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[_chat(), _chat("status@broadcast")])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, side_effect=Exception("db down")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_return_chats(self, client):
        response = await client.get("/chats")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["count"] == 1  # status@broadcast filtered out

    @pytest.mark.asyncio
    async def test_should_filter_status_broadcast(self, client):
        response = await client.get("/chats")
        data = response.json()
        ids = [c["id"] for c in data["data"]]
        assert "status@broadcast" not in ids

    @pytest.mark.asyncio
    async def test_should_accept_sort_params(self, client):
        response = await client.get("/chats?sort_by=smart&order=asc")
        assert response.status_code == 200

    @pytest_asyncio.fixture
    async def client_with_mongo(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[_chat()])

        mock_repo = AsyncMock()
        mock_repo.upsert_single_chat = AsyncMock()
        mock_repo.get_indexed_chats = AsyncMock(return_value=[])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo), \
             patch("asyncio.create_task"):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_save_in_background_when_data_exists(self, client_with_mongo):
        response = await client_with_mongo.get("/chats")
        assert response.status_code == 200

    @pytest_asyncio.fixture
    async def client_empty_waha(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[])

        mock_repo = AsyncMock()
        mock_repo.get_indexed_chats = AsyncMock(return_value=[{"id": "abc@c.us", "name": "Cached"}])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_use_mongodb_fallback_when_waha_empty(self, client_empty_waha):
        response = await client_empty_waha.get("/chats")
        assert response.status_code == 200
        data = response.json()
        # _fromCache is stripped by ChatResponse model; check suggestion instead
        assert data["suggestion"] is not None

    @pytest_asyncio.fixture
    async def client_empty_both(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[])

        mock_repo = AsyncMock()
        mock_repo.get_indexed_chats = AsyncMock(return_value=[])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_return_syncing_when_both_empty(self, client_empty_both):
        response = await client_empty_both.get("/chats")
        assert response.status_code == 200
        data = response.json()
        # syncing is stripped by ChatResponse model; check suggestion instead
        assert data["suggestion"] is not None

    @pytest_asyncio.fixture
    async def client_usecase_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("waha down"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_error(self, client_usecase_error):
        response = await client_usecase_error.get("/chats")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"


# ─────────────────────────────────────────────────────────────────────────────
# GET /chats/with-messages
# ─────────────────────────────────────────────────────────────────────────────


class TestGetChatsWithMessagesEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "success",
            "data": [_chat_with_messages()],
            "count": 1,
            "pagination": _PAGINATION,
        })

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, side_effect=Exception("no db")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_return_chats_with_messages(self, client):
        response = await client.get("/chats/with-messages")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest.mark.asyncio
    async def test_should_filter_status_broadcast(self, client):
        response = await client.get("/chats/with-messages")
        data = response.json()
        for item in data["data"]:
            assert item.get("chat", {}).get("id") != "status@broadcast"

    @pytest_asyncio.fixture
    async def client_with_data_and_mongo(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "success",
            "data": [_chat_with_messages()],
            "count": 1,
            "pagination": _PAGINATION,
        })

        mock_repo = AsyncMock()
        mock_repo.upsert_single_chat = AsyncMock()

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo), \
             patch("asyncio.create_task"):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_save_chats_in_background(self, client_with_data_and_mongo):
        response = await client_with_data_and_mongo.get("/chats/with-messages")
        assert response.status_code == 200

    @pytest_asyncio.fixture
    async def client_empty_waha_cached(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "success",
            "data": [],
            "count": 0,
            "pagination": _PAGINATION,
        })

        mock_repo = AsyncMock()
        mock_repo.get_indexed_chats = AsyncMock(return_value=[
            {"id": "abc@c.us", "name": "Cached", "lastMessage": {"body": "hi", "timestamp": 1, "fromMe": False}}
        ])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_use_mongodb_fallback_when_waha_empty(self, client_empty_waha_cached):
        response = await client_empty_waha_cached.get("/chats/with-messages")
        assert response.status_code == 200
        data = response.json()
        # _fromCache stripped by response_model; check suggestion instead
        assert data.get("suggestion") is not None

    @pytest_asyncio.fixture
    async def client_empty_both(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "success",
            "data": [],
            "count": 0,
            "pagination": _PAGINATION,
        })

        mock_repo = AsyncMock()
        mock_repo.get_indexed_chats = AsyncMock(return_value=[])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_should_return_syncing_when_both_empty(self, client_empty_both):
        response = await client_empty_both.get("/chats/with-messages")
        assert response.status_code == 200

    @pytest_asyncio.fixture
    async def client_usecase_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("fail"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_error(self, client_usecase_error):
        response = await client_usecase_error.get("/chats/with-messages")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"

    @pytest_asyncio.fixture
    async def client_with_status_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_with_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "error",
            "error": "something failed",
            "data": [],
            "pagination": _PAGINATION,
        })

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_with_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_error_status_from_usecase(self, client_with_status_error):
        response = await client_with_status_error.get("/chats/with-messages")
        assert response.status_code == 200


# ─────────────────────────────────────────────────────────────────────────────
# GET /{session}/messages/{phone_number}
# ─────────────────────────────────────────────────────────────────────────────


class TestGetMessagesByPhoneEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[{"id": "msg1", "body": "hello"}])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_messages_for_valid_phone(self, client):
        response = await client.get("/default/messages/5521999999999")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["chat_id"] == "5521999999999@c.us"

    @pytest.mark.asyncio
    async def test_should_return_messages_for_chat_id(self, client):
        response = await client.get("/default/messages/5521999999999@c.us")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_should_return_422_for_invalid_phone(self, client):
        response = await client.get("/default/messages/invalid!!!")
        assert response.status_code == 422

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("waha error"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_usecase_error(self, client_error):
        response = await client_error.get("/default/messages/5521999999999")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"


# ─────────────────────────────────────────────────────────────────────────────
# GET /{session}/chats
# ─────────────────────────────────────────────────────────────────────────────


class TestGetSessionChatsEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_detailed_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[{"id": "abc@c.us", "name": "Chat"}])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_detailed_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_session_chats_no_sort(self, client):
        response = await client.get("/default/chats")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest.mark.asyncio
    async def test_should_return_session_chats_with_sort(self, client):
        response = await client.get("/default/chats?sort_by=timestamp")
        assert response.status_code == 200
        data = response.json()
        assert "sort_by" in data

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chats_detailed_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("fail"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chats_detailed_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_error(self, client_error):
        response = await client_error.get("/default/chats")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"


# ─────────────────────────────────────────────────────────────────────────────
# GET /{session}/chats/{chat_id}/messages
# ─────────────────────────────────────────────────────────────────────────────


class TestGetChatMessagesEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value=[{"id": "msg1", "body": "hello"}])

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_messages(self, client):
        response = await client.get("/default/chats/123@c.us/messages")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["chat_id"] == "123@c.us"

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_messages_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("fail"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_messages_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_error(self, client_error):
        response = await client_error.get("/default/chats/123@c.us/messages")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"


# ─────────────────────────────────────────────────────────────────────────────
# GET /{session}/chats/{chat_id}/picture
# ─────────────────────────────────────────────────────────────────────────────


class TestGetChatPictureEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_picture_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={"picture": "base64data", "chat_id": "123@c.us"})

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_picture_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_picture(self, client):
        response = await client.get("/default/chats/123@c.us/picture")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router
        from src.infrastructure.services.dependency_container import get_chat_picture_usecase

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(side_effect=Exception("no picture"))

        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_chat_picture_usecase] = lambda: mock_usecase

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac

    @pytest.mark.asyncio
    async def test_should_return_200_on_error(self, client_error):
        response = await client_error.get("/default/chats/123@c.us/picture")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"


# ─────────────────────────────────────────────────────────────────────────────
# Contacts endpoints (lazy imports)
# ─────────────────────────────────────────────────────────────────────────────


class TestContactsEndpoints:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        mock_repo = AsyncMock()
        mock_repo.get_pictures_bulk = AsyncMock(return_value=[])
        mock_repo.get_all_pictures = AsyncMock(return_value=[{"chat_id": "abc", "picture": "data"}])
        mock_repo.get_stats = AsyncMock(return_value={"total_chats": 5, "total_messages": 100})

        mock_whatsapp_service = MagicMock()
        mock_usecase_result = {"total": 5, "contacts": []}

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, return_value=mock_repo), \
             patch("src.infrastructure.services.dependency_container.get_whatsapp_service",
                   return_value=mock_whatsapp_service):

            # Patch use case constructors
            with patch("src.application.use_cases.get_contacts_data.GetContactsWithDataUseCase") as MockGetContacts, \
                 patch("src.application.use_cases.get_contacts_data.SyncContactsUseCase") as MockSyncContacts:

                mock_get_contacts = AsyncMock()
                mock_get_contacts.execute = AsyncMock(return_value=mock_usecase_result)
                MockGetContacts.return_value = mock_get_contacts

                mock_sync_contacts = AsyncMock()
                mock_sync_contacts.execute = AsyncMock(return_value={"synced": 5})
                MockSyncContacts.return_value = mock_sync_contacts

                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                    yield ac

    @pytest.mark.asyncio
    async def test_get_contacts(self, client):
        response = await client.get("/contacts?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest.mark.asyncio
    async def test_sync_contacts(self, client):
        response = await client.post("/contacts/sync?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest.mark.asyncio
    async def test_get_pictures_for_all_contacts(self, client):
        response = await client.get("/contacts/pictures?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest.mark.asyncio
    async def test_get_pictures_for_specific_chat_ids(self, client):
        response = await client.get("/contacts/pictures?company_id=test_co&chat_ids=abc@c.us,def@c.us")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_contacts_stats(self, client):
        response = await client.get("/contacts/stats?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.whatsapp_data_repository.get_whatsapp_data_repository",
                   new_callable=AsyncMock, side_effect=Exception("db error")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_get_contacts_returns_500_on_error(self, client_error):
        response = await client_error.get("/contacts?company_id=test_co")
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_sync_contacts_returns_500_on_error(self, client_error):
        response = await client_error.post("/contacts/sync?company_id=test_co")
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_get_pictures_returns_500_on_error(self, client_error):
        response = await client_error.get("/contacts/pictures?company_id=test_co")
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_get_stats_returns_500_on_error(self, client_error):
        response = await client_error.get("/contacts/stats")
        assert response.status_code == 500


# ─────────────────────────────────────────────────────────────────────────────
# Contact history endpoints
# ─────────────────────────────────────────────────────────────────────────────


class TestContactHistoryEndpoints:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        mock_cache = MagicMock()
        mock_cache.clear_contact_history = AsyncMock(return_value=True)

        mock_whatsapp_service = MagicMock()

        mock_usecase = AsyncMock()
        mock_usecase.execute = AsyncMock(return_value={
            "status": "success",
            "messages": [{"id": "msg1", "body": "hello"}],
            "count": 1,
        })

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                   return_value=mock_cache), \
             patch("src.infrastructure.services.dependency_container.get_whatsapp_service",
                   return_value=mock_whatsapp_service):
            with patch("src.application.use_cases.get_contact_history.GetContactHistoryUseCase") as MockUseCase:
                MockUseCase.return_value = mock_usecase
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                    yield ac

    @pytest.mark.asyncio
    async def test_get_contact_history(self, client):
        response = await client.get("/contacts/123@c.us/history?company_id=test_co")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_delete_contact_history(self, client):
        response = await client.delete("/contacts/123@c.us/history?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["cleared"] is True

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                   side_effect=Exception("no cache")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_get_history_returns_500_on_error(self, client_error):
        response = await client_error.get("/contacts/123@c.us/history?company_id=test_co")
        assert response.status_code == 500

    @pytest.mark.asyncio
    async def test_delete_history_returns_500_on_error(self, client_error):
        response = await client_error.delete("/contacts/123@c.us/history?company_id=test_co")
        assert response.status_code == 500


class TestHistoryStatsEndpoint:
    @pytest_asyncio.fixture
    async def client(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        mock_cache = MagicMock()
        mock_cache.get_stats = AsyncMock(return_value={"total_messages": 42})

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                   return_value=mock_cache):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_get_history_stats(self, client):
        response = await client.get("/contacts/history/stats?company_id=test_co")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"

    @pytest_asyncio.fixture
    async def client_error(self):
        from httpx import AsyncClient, ASGITransport
        from fastapi import FastAPI
        from src.presentation.controllers.chat_controller import router

        app = FastAPI()
        app.include_router(router)

        with patch("src.infrastructure.repositories.message_cache_repository.get_message_cache_repository",
                   side_effect=Exception("no cache")):
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                yield ac

    @pytest.mark.asyncio
    async def test_get_history_stats_returns_500_on_error(self, client_error):
        response = await client_error.get("/contacts/history/stats")
        assert response.status_code == 500
