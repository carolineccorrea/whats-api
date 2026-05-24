"""Unit tests for whatsapp_data_repository.py — 100% coverage goal."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


class _AsyncIter:
    """Async iterator for mocking motor cursors."""

    def __init__(self, items):
        self._items = list(items)

    def __aiter__(self):
        return _AsyncIterHelper(iter(self._items))


class _AsyncIterHelper:
    def __init__(self, it):
        self._it = it

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


class _MockCursor(_AsyncIter):
    """Chainable mock cursor (supports .sort().limit() AND direct async for)."""

    def sort(self, *args, **kwargs):
        return self

    def limit(self, n):
        return _AsyncIter(self._items[:n])


def _make_repo(docs=None):
    """Create WhatsAppDataRepository with a mocked motor database."""
    from src.infrastructure.repositories.whatsapp_data_repository import WhatsAppDataRepository

    mock_collection = MagicMock()

    # find_one
    mock_collection.find_one = AsyncMock(return_value=docs[0] if docs else None)

    # update_one, delete_many, count_documents, bulk_write
    mock_result = MagicMock()
    mock_result.deleted_count = 2
    mock_result.upserted_count = 1
    mock_result.modified_count = 0
    mock_collection.update_one = AsyncMock(return_value=mock_result)
    mock_collection.delete_many = AsyncMock(return_value=mock_result)
    mock_collection.count_documents = AsyncMock(return_value=5)
    mock_collection.bulk_write = AsyncMock(return_value=mock_result)
    mock_collection.create_index = AsyncMock()

    # cursor supports chaining (.sort().limit()) AND direct async iteration
    cursor_items = docs or []
    mock_cursor = _MockCursor(cursor_items)
    mock_collection.find.return_value = mock_cursor

    mock_db = MagicMock()
    mock_db.__getitem__ = MagicMock(return_value=mock_collection)

    repo = WhatsAppDataRepository(mock_db)
    return repo, mock_collection


# ─────────────────────────────────────────────────────────────────────────────
# WhatsAppDataRepository.initialize
# ─────────────────────────────────────────────────────────────────────────────


class TestInitialize:
    @pytest.mark.asyncio
    async def test_should_create_indexes(self):
        repo, mock_col = _make_repo()
        await repo.initialize()
        assert mock_col.create_index.await_count > 0

    @pytest.mark.asyncio
    async def test_should_handle_index_error(self):
        repo, mock_col = _make_repo()
        mock_col.create_index = AsyncMock(side_effect=Exception("index already exists"))
        # Should not raise
        await repo.initialize()


# ─────────────────────────────────────────────────────────────────────────────
# Contacts
# ─────────────────────────────────────────────────────────────────────────────


class TestGetContacts:
    @pytest.mark.asyncio
    async def test_should_return_contacts_when_found(self):
        doc = {"company_id": "co1", "session": "default", "contacts": [{"id": "abc"}]}
        repo, _ = _make_repo([doc])
        result = await repo.get_contacts("co1")
        assert result == [{"id": "abc"}]

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_found(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(return_value=None)
        result = await repo.get_contacts("co1")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(side_effect=Exception("db error"))
        result = await repo.get_contacts("co1")
        assert result is None


class TestSaveContacts:
    @pytest.mark.asyncio
    async def test_should_save_contacts(self):
        repo, mock_col = _make_repo()
        result = await repo.save_contacts("co1", "default", [{"id": "abc"}])
        assert result is True
        mock_col.update_one.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.update_one = AsyncMock(side_effect=Exception("db error"))
        result = await repo.save_contacts("co1", "default", [])
        assert result is False


class TestDeleteContacts:
    @pytest.mark.asyncio
    async def test_should_delete_with_session(self):
        repo, mock_col = _make_repo()
        count = await repo.delete_contacts("co1", session="default")
        assert count == 2

    @pytest.mark.asyncio
    async def test_should_delete_all_sessions(self):
        repo, mock_col = _make_repo()
        count = await repo.delete_contacts("co1")
        assert count == 2

    @pytest.mark.asyncio
    async def test_should_return_zero_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.delete_many = AsyncMock(side_effect=Exception("db error"))
        count = await repo.delete_contacts("co1")
        assert count == 0


# ─────────────────────────────────────────────────────────────────────────────
# Pictures
# ─────────────────────────────────────────────────────────────────────────────


class TestGetPicture:
    @pytest.mark.asyncio
    async def test_should_return_picture_url(self):
        doc = {"company_id": "co1", "chat_id": "abc@c.us", "picture_url": "https://example.com/pic.jpg"}
        repo, _ = _make_repo([doc])
        result = await repo.get_picture("co1", "abc@c.us")
        assert result == "https://example.com/pic.jpg"

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_found(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(return_value=None)
        result = await repo.get_picture("co1", "abc@c.us")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(side_effect=Exception("error"))
        result = await repo.get_picture("co1", "abc@c.us")
        assert result is None


class TestSavePicture:
    @pytest.mark.asyncio
    async def test_should_save_picture(self):
        repo, mock_col = _make_repo()
        result = await repo.save_picture("co1", "abc@c.us", "https://pic.jpg")
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.update_one = AsyncMock(side_effect=Exception("error"))
        result = await repo.save_picture("co1", "abc@c.us", "https://pic.jpg")
        assert result is False


class TestGetPicturesBulk:
    @pytest.mark.asyncio
    async def test_should_return_dict_of_pictures(self):
        docs = [
            {"chat_id": "abc@c.us", "picture_url": "https://a.jpg"},
            {"chat_id": "def@c.us", "picture_url": "https://b.jpg"},
        ]
        repo, mock_col = _make_repo(docs)
        result = await repo.get_pictures_bulk("co1", ["abc@c.us", "def@c.us"])
        assert result == {"abc@c.us": "https://a.jpg", "def@c.us": "https://b.jpg"}

    @pytest.mark.asyncio
    async def test_should_return_empty_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find = MagicMock(side_effect=Exception("error"))
        result = await repo.get_pictures_bulk("co1", ["abc@c.us"])
        assert result == {}


class TestSavePicturesBulk:
    @pytest.mark.asyncio
    async def test_should_save_bulk(self):
        repo, mock_col = _make_repo()
        result = await repo.save_pictures_bulk("co1", {"abc@c.us": "https://a.jpg"})
        assert result == 1  # upserted_count

    @pytest.mark.asyncio
    async def test_should_return_zero_for_empty_dict(self):
        repo, mock_col = _make_repo()
        result = await repo.save_pictures_bulk("co1", {})
        assert result == 0

    @pytest.mark.asyncio
    async def test_should_return_zero_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.bulk_write = AsyncMock(side_effect=Exception("error"))
        result = await repo.save_pictures_bulk("co1", {"abc@c.us": "https://a.jpg"})
        assert result == 0


class TestGetAllPictures:
    @pytest.mark.asyncio
    async def test_should_return_all_pictures(self):
        docs = [{"chat_id": "abc@c.us", "picture_url": "https://a.jpg"}]
        repo, mock_col = _make_repo(docs)
        result = await repo.get_all_pictures("co1")
        assert result == {"abc@c.us": "https://a.jpg"}

    @pytest.mark.asyncio
    async def test_should_return_empty_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find = MagicMock(side_effect=Exception("error"))
        result = await repo.get_all_pictures("co1")
        assert result == {}


# ─────────────────────────────────────────────────────────────────────────────
# Chats
# ─────────────────────────────────────────────────────────────────────────────


class TestGetChats:
    @pytest.mark.asyncio
    async def test_should_return_chats(self):
        doc = {"company_id": "co1", "session": "default", "chats": [{"id": "abc@c.us"}]}
        repo, _ = _make_repo([doc])
        result = await repo.get_chats("co1")
        assert result == [{"id": "abc@c.us"}]

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_found(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(return_value=None)
        result = await repo.get_chats("co1")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find_one = AsyncMock(side_effect=Exception("error"))
        result = await repo.get_chats("co1")
        assert result is None


class TestSaveChats:
    @pytest.mark.asyncio
    async def test_should_save_chats(self):
        repo, mock_col = _make_repo()
        result = await repo.save_chats("co1", "default", [{"id": "abc@c.us"}])
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.update_one = AsyncMock(side_effect=Exception("error"))
        result = await repo.save_chats("co1", "default", [])
        assert result is False


class TestUpsertSingleChat:
    @pytest.mark.asyncio
    async def test_should_upsert_chat_with_id(self):
        repo, mock_col = _make_repo()
        result = await repo.upsert_single_chat("default", {"id": "abc@c.us", "name": "Test"})
        assert result is True

    @pytest.mark.asyncio
    async def test_should_upsert_chat_with_chat_id(self):
        repo, mock_col = _make_repo()
        result = await repo.upsert_single_chat("default", {"chatId": "abc@c.us", "name": "Test"})
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_when_no_chat_id(self):
        repo, mock_col = _make_repo()
        result = await repo.upsert_single_chat("default", {"name": "No ID Chat"})
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.update_one = AsyncMock(side_effect=Exception("error"))
        result = await repo.upsert_single_chat("default", {"id": "abc@c.us"})
        assert result is False


class TestGetIndexedChats:
    @pytest.mark.asyncio
    async def test_should_return_indexed_chats(self):
        docs = [{"chat_id": "abc@c.us", "name": "Test", "isGroup": False, "timestamp": 1000,
                 "unreadCount": 0, "lastMessage": None}]
        repo, mock_col = _make_repo(docs)
        result = await repo.get_indexed_chats("default")
        assert len(result) == 1
        assert result[0]["id"] == "abc@c.us"
        assert result[0]["_fromCache"] is True

    @pytest.mark.asyncio
    async def test_should_return_empty_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.find = MagicMock(side_effect=Exception("error"))
        result = await repo.get_indexed_chats("default")
        assert result == []


# ─────────────────────────────────────────────────────────────────────────────
# Stats and clear
# ─────────────────────────────────────────────────────────────────────────────


class TestGetStats:
    @pytest.mark.asyncio
    async def test_should_return_stats_with_company_id(self):
        repo, mock_col = _make_repo()
        mock_col.count_documents = AsyncMock(return_value=3)
        result = await repo.get_stats("co1")
        assert result["company_id"] == "co1"
        assert result["total_documents"] == 9  # 3 collections * 3

    @pytest.mark.asyncio
    async def test_should_return_stats_without_company_id(self):
        repo, mock_col = _make_repo()
        mock_col.count_documents = AsyncMock(return_value=5)
        result = await repo.get_stats()
        assert result["company_id"] == "all"

    @pytest.mark.asyncio
    async def test_should_return_error_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.count_documents = AsyncMock(side_effect=Exception("db down"))
        result = await repo.get_stats("co1")
        assert "error" in result


class TestClearCompanyData:
    @pytest.mark.asyncio
    async def test_should_clear_all_company_data(self):
        repo, mock_col = _make_repo()
        result = await repo.clear_company_data("co1")
        assert "contacts" in result
        assert "pictures" in result
        assert "chats" in result

    @pytest.mark.asyncio
    async def test_should_return_empty_on_exception(self):
        repo, mock_col = _make_repo()
        mock_col.delete_many = AsyncMock(side_effect=Exception("error"))
        result = await repo.clear_company_data("co1")
        assert result == {}


# ─────────────────────────────────────────────────────────────────────────────
# get_whatsapp_data_repository singleton
# ─────────────────────────────────────────────────────────────────────────────


class TestGetWhatsAppDataRepository:
    @pytest.mark.asyncio
    async def test_should_return_repository(self):
        import src.infrastructure.repositories.whatsapp_data_repository as _module
        _module._repository = None

        mock_db = MagicMock()
        mock_collection = MagicMock()
        mock_collection.create_index = AsyncMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        with patch("src.infrastructure.database.mongodb.MongoDB.get_database", return_value=mock_db):
            repo = await _module.get_whatsapp_data_repository()

        assert repo is not None
        _module._repository = None

    @pytest.mark.asyncio
    async def test_should_return_existing_singleton(self):
        import src.infrastructure.repositories.whatsapp_data_repository as _module
        from src.infrastructure.repositories.whatsapp_data_repository import WhatsAppDataRepository

        mock_db = MagicMock()
        existing_repo = WhatsAppDataRepository(mock_db)
        _module._repository = existing_repo

        result = await _module.get_whatsapp_data_repository()
        assert result is existing_repo

        _module._repository = None


class TestInitWhatsAppDataRepository:
    @pytest.mark.asyncio
    async def test_should_initialize_repository(self):
        import src.infrastructure.repositories.whatsapp_data_repository as _module
        _module._repository = None

        mock_db = MagicMock()
        mock_collection = MagicMock()
        mock_collection.create_index = AsyncMock()
        mock_db.__getitem__ = MagicMock(return_value=mock_collection)

        with patch("src.infrastructure.database.mongodb.MongoDB.get_database", return_value=mock_db):
            repo = await _module.init_whatsapp_data_repository()

        assert repo is not None
        _module._repository = None
