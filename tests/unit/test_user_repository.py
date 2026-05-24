"""Testes unitários para MongoUserRepository."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from src.domain.entities.user import UserCreate, UserUpdate


def _make_repo():
    from src.infrastructure.repositories.user_repository import MongoUserRepository

    mock_db = MagicMock()
    mock_db.users = MagicMock()
    repo = MongoUserRepository(mock_db)
    return repo, mock_db.users


def _user_doc(email="test@example.com", is_active=True):
    oid = ObjectId()
    return {
        "_id": str(oid),
        "email": email,
        "password": "secret123",
        "name": "Test User",
        "is_active": is_active,
        "company_id": "comp1",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }


class TestCreateUser:
    @pytest.mark.asyncio
    async def test_should_create_user_successfully(self):
        repo, collection = _make_repo()
        doc = _user_doc()
        oid = ObjectId()
        collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id=oid))
        doc["_id"] = str(oid)
        collection.find_one = AsyncMock(return_value=doc)

        user_data = UserCreate(
            email=doc["email"],
            password="secret",
            name="Test User",
            company_id=doc["company_id"],
        )

        result = await repo.create_user(user_data)
        assert result.email == doc["email"]

    @pytest.mark.asyncio
    async def test_should_raise_value_error_on_duplicate_key(self):
        repo, collection = _make_repo()
        collection.insert_one = AsyncMock(side_effect=DuplicateKeyError("duplicate"))

        user_data = UserCreate(
            email="dup@example.com",
            password="secret",
            name="Dup User",
        )

        with pytest.raises(ValueError, match="Email já está em uso"):
            await repo.create_user(user_data)

    @pytest.mark.asyncio
    async def test_should_reraise_unexpected_exception(self):
        repo, collection = _make_repo()
        collection.insert_one = AsyncMock(side_effect=Exception("db error"))

        user_data = UserCreate(email="e@example.com", password="secret", name="E User")

        with pytest.raises(Exception, match="db error"):
            await repo.create_user(user_data)


class TestGetUserById:
    @pytest.mark.asyncio
    async def test_should_return_user_when_found(self):
        repo, collection = _make_repo()
        oid = ObjectId()
        doc = _user_doc()
        doc["_id"] = str(oid)
        collection.find_one = AsyncMock(return_value=doc)

        result = await repo.get_user_by_id(str(oid))
        assert result is not None
        assert result.email == doc["email"]

    @pytest.mark.asyncio
    async def test_should_return_none_for_invalid_object_id(self):
        repo, collection = _make_repo()

        result = await repo.get_user_by_id("not-an-objectid")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_found(self):
        repo, collection = _make_repo()
        collection.find_one = AsyncMock(return_value=None)

        result = await repo.get_user_by_id(str(ObjectId()))
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, collection = _make_repo()
        collection.find_one = AsyncMock(side_effect=Exception("db error"))

        result = await repo.get_user_by_id(str(ObjectId()))
        assert result is None


class TestGetUserByEmail:
    @pytest.mark.asyncio
    async def test_should_return_user_when_found(self):
        repo, collection = _make_repo()
        doc = _user_doc()
        collection.find_one = AsyncMock(return_value=doc)

        result = await repo.get_user_by_email(doc["email"])
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_found(self):
        repo, collection = _make_repo()
        collection.find_one = AsyncMock(return_value=None)

        result = await repo.get_user_by_email("unknown@test.com")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, collection = _make_repo()
        collection.find_one = AsyncMock(side_effect=Exception("error"))

        result = await repo.get_user_by_email("test@test.com")
        assert result is None


class TestUpdateUser:
    @pytest.mark.asyncio
    async def test_should_return_updated_user(self):
        repo, collection = _make_repo()
        oid = ObjectId()
        doc = _user_doc()
        doc["_id"] = str(oid)
        collection.update_one = AsyncMock(return_value=MagicMock(modified_count=1))
        collection.find_one = AsyncMock(return_value=doc)

        update = UserUpdate(name="New Name")
        result = await repo.update_user(str(oid), update)
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_return_none_for_invalid_id(self):
        repo, collection = _make_repo()

        update = UserUpdate(name="New Name")
        result = await repo.update_user("invalid-id", update)
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_current_user_when_no_update_data(self):
        repo, collection = _make_repo()
        oid = ObjectId()
        doc = _user_doc()
        doc["_id"] = str(oid)
        collection.find_one = AsyncMock(return_value=doc)

        update = UserUpdate()  # empty update
        result = await repo.update_user(str(oid), update)
        # Returns current user without calling update_one
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(self):
        repo, collection = _make_repo()
        collection.update_one = AsyncMock(side_effect=Exception("error"))

        result = await repo.update_user(str(ObjectId()), UserUpdate(name="New"))
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_not_modified(self):
        repo, collection = _make_repo()
        collection.update_one = AsyncMock(return_value=MagicMock(modified_count=0))

        result = await repo.update_user(str(ObjectId()), UserUpdate(name="New"))
        assert result is None


class TestDeleteUser:
    @pytest.mark.asyncio
    async def test_should_return_true_on_success(self):
        repo, collection = _make_repo()
        oid = ObjectId()
        collection.update_one = AsyncMock(return_value=MagicMock(modified_count=1))

        result = await repo.delete_user(str(oid))
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_for_invalid_id(self):
        repo, collection = _make_repo()

        result = await repo.delete_user("invalid-id")
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_when_not_found(self):
        repo, collection = _make_repo()
        collection.update_one = AsyncMock(return_value=MagicMock(modified_count=0))

        result = await repo.delete_user(str(ObjectId()))
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, collection = _make_repo()
        collection.update_one = AsyncMock(side_effect=Exception("error"))

        result = await repo.delete_user(str(ObjectId()))
        assert result is False


class TestListUsers:
    @pytest.mark.asyncio
    async def test_should_return_list_of_users(self):
        repo, collection = _make_repo()
        doc1 = _user_doc(email="a@test.com")
        doc2 = _user_doc(email="b@test.com")

        async def async_gen(*args, **kwargs):
            for d in [doc1, doc2]:
                yield d

        mock_cursor = MagicMock()
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.__aiter__ = lambda self: async_gen()
        collection.find = MagicMock(return_value=mock_cursor)

        result = await repo.list_users()
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_should_filter_by_company_id(self):
        repo, collection = _make_repo()
        doc = _user_doc(email="c@test.com")

        async def async_gen(*args, **kwargs):
            yield doc

        mock_cursor = MagicMock()
        mock_cursor.skip = MagicMock(return_value=mock_cursor)
        mock_cursor.limit = MagicMock(return_value=mock_cursor)
        mock_cursor.__aiter__ = lambda self: async_gen()
        collection.find = MagicMock(return_value=mock_cursor)

        result = await repo.list_users(company_id="comp1")
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_should_return_empty_list_on_exception(self):
        repo, collection = _make_repo()
        collection.find = MagicMock(side_effect=Exception("error"))

        result = await repo.list_users()
        assert result == []


class TestUserExists:
    @pytest.mark.asyncio
    async def test_should_return_true_when_user_exists(self):
        repo, collection = _make_repo()
        collection.count_documents = AsyncMock(return_value=1)

        result = await repo.user_exists("test@test.com")
        assert result is True

    @pytest.mark.asyncio
    async def test_should_return_false_when_user_does_not_exist(self):
        repo, collection = _make_repo()
        collection.count_documents = AsyncMock(return_value=0)

        result = await repo.user_exists("none@test.com")
        assert result is False

    @pytest.mark.asyncio
    async def test_should_return_false_on_exception(self):
        repo, collection = _make_repo()
        collection.count_documents = AsyncMock(side_effect=Exception("error"))

        result = await repo.user_exists("error@test.com")
        assert result is False
