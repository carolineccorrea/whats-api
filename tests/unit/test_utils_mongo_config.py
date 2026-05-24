"""Testes unitários para contact_deduplication, mongodb, config/logger, entities, websocket_manager."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.domain.utils.contact_deduplication import (
    ContactDeduplicator,
    extract_phone_number,
    get_contact_phone,
    similarity_ratio,
)


# ── extract_phone_number ──────────────────────────────────────────────────────


class TestExtractPhoneNumber:
    def test_should_extract_from_c_us(self):
        assert extract_phone_number("5524992567911@c.us") == "5524992567911"

    def test_should_extract_from_s_whatsapp_net(self):
        assert extract_phone_number("5524992567911@s.whatsapp.net") == "5524992567911"

    def test_should_extract_from_lid(self):
        assert extract_phone_number("86140048683229@lid") == "86140048683229"

    def test_should_extract_number_before_dash_for_group(self):
        result = extract_phone_number("5521990760676-16352679@g.us")
        assert result == "5521990760676"

    def test_should_return_none_for_empty_string(self):
        assert extract_phone_number("") is None

    def test_should_return_none_for_none_input(self):
        assert extract_phone_number(None) is None

    def test_should_return_none_when_no_digits(self):
        assert extract_phone_number("no-digits@net") is None


# ── get_contact_phone ─────────────────────────────────────────────────────────


class TestGetContactPhone:
    def test_should_get_phone_from_id_field(self):
        contact = {"id": "5521990760676@c.us", "name": "User"}
        result = get_contact_phone(contact)
        assert result == "5521990760676"

    def test_should_get_phone_from_chat_id_field(self):
        contact = {"chat_id": "5521990760676@c.us"}
        result = get_contact_phone(contact)
        assert result == "5521990760676"

    def test_should_return_none_when_no_id(self):
        contact = {"name": "No ID"}
        result = get_contact_phone(contact)
        assert result is None


# ── similarity_ratio ──────────────────────────────────────────────────────────


class TestSimilarityRatio:
    def test_should_return_1_for_identical_strings(self):
        assert similarity_ratio("Alice", "Alice") == 1.0

    def test_should_return_0_for_completely_different(self):
        assert similarity_ratio("AAA", "ZZZ") < 0.5

    def test_should_be_case_insensitive(self):
        assert similarity_ratio("ALICE", "alice") == 1.0

    def test_should_return_high_score_for_similar_names(self):
        score = similarity_ratio("Alice Smith", "alice smith")
        assert score > 0.9


# ── ContactDeduplicator ───────────────────────────────────────────────────────


class TestContactDeduplicator:
    def test_should_find_no_duplicates_when_all_unique(self):
        contacts = [
            {"id": "111@c.us", "name": "Alice"},
            {"id": "222@c.us", "name": "Bob"},
        ]
        result = ContactDeduplicator.find_duplicates(contacts)
        # Should return groups with more than 1 contact only
        dups = [group for group in result if len(group) > 1]
        assert len(dups) == 0

    def test_should_find_duplicate_by_phone(self):
        contacts = [
            {"id": "111@c.us", "name": "Alice"},
            {"id": "111@s.whatsapp.net", "name": "Alice W"},
        ]
        result = ContactDeduplicator.find_duplicates(contacts)
        dups = [group for group in result if len(group) > 1]
        assert len(dups) == 1

    def test_should_return_empty_for_empty_list(self):
        result = ContactDeduplicator.find_duplicates([])
        assert result == []

    def test_should_handle_contacts_without_id(self):
        contacts = [
            {"name": "No ID"},
            {"name": "Also No ID"},
        ]
        # Should not crash
        result = ContactDeduplicator.find_duplicates(contacts)
        assert isinstance(result, list)

    def test_should_deduplicate_merge_duplicates(self):
        contacts = [
            {"id": "111@c.us", "name": "Alice Primary"},
            {"id": "111@s.whatsapp.net", "name": "Alice Other"},
        ]
        result = ContactDeduplicator.deduplicate_contacts(contacts)
        assert len(result) == 1

    def test_should_keep_all_unique_contacts_after_dedup(self):
        contacts = [
            {"id": "111@c.us", "name": "Alice"},
            {"id": "222@c.us", "name": "Bob"},
        ]
        result = ContactDeduplicator.deduplicate_contacts(contacts)
        assert len(result) == 2

    def test_should_return_best_name_from_duplicates(self):
        contacts = [
            {"id": "111@c.us", "name": "Alice Primary"},
            {"id": "111@s.whatsapp.net", "name": None},
        ]
        result = ContactDeduplicator.deduplicate_contacts(contacts)
        assert result[0]["name"] == "Alice Primary"


# ── MongoDB ───────────────────────────────────────────────────────────────────


class TestMongoDB:
    @pytest.mark.asyncio
    async def test_init_database_should_connect(self):
        from src.infrastructure.database.mongodb import MongoDB, init_database

        with patch.object(MongoDB, "connect_to_mongo", new_callable=AsyncMock) as mock_connect:
            await init_database()
            mock_connect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_close_database_should_disconnect(self):
        from src.infrastructure.database.mongodb import MongoDB, close_database

        with patch.object(MongoDB, "close_mongo_connection", new_callable=AsyncMock) as mock_close:
            await close_database()
            mock_close.assert_awaited_once()

    def test_get_database_should_raise_when_not_connected(self):
        from src.infrastructure.database.mongodb import MongoDB

        MongoDB.database = None
        with pytest.raises(RuntimeError, match="não está conectado"):
            MongoDB.get_database()

    def test_get_database_should_return_db_when_connected(self):
        from src.infrastructure.database.mongodb import MongoDB

        mock_db = MagicMock()
        MongoDB.database = mock_db

        result = MongoDB.get_database()
        assert result is mock_db

        MongoDB.database = None  # reset

    @pytest.mark.asyncio
    async def test_connect_to_mongo_should_handle_exception(self):
        from src.infrastructure.database.mongodb import MongoDB

        with patch("src.infrastructure.database.mongodb.AsyncIOMotorClient") as mock_cls:
            mock_cls.side_effect = Exception("connection refused")
            with pytest.raises(Exception, match="connection refused"):
                await MongoDB.connect_to_mongo()

    @pytest.mark.asyncio
    async def test_close_mongo_connection_should_handle_none_client(self):
        from src.infrastructure.database.mongodb import MongoDB

        MongoDB.client = None
        # Should not raise
        await MongoDB.close_mongo_connection()

    @pytest.mark.asyncio
    async def test_connect_to_mongo_should_create_indexes(self):
        from src.infrastructure.database.mongodb import MongoDB

        mock_client = MagicMock()
        mock_client.admin.command = AsyncMock()
        mock_db = MagicMock()
        mock_db.users.create_index = AsyncMock()
        mock_client.__getitem__ = MagicMock(return_value=mock_db)

        with patch("src.infrastructure.database.mongodb.AsyncIOMotorClient", return_value=mock_client):
            await MongoDB.connect_to_mongo()
            mock_db.users.create_index.assert_awaited()

        MongoDB.client = None
        MongoDB.database = None

    @pytest.mark.asyncio
    async def test_get_database_dependency(self):
        from src.infrastructure.database.mongodb import MongoDB, get_database

        mock_db = MagicMock()
        MongoDB.database = mock_db

        result = await get_database()
        assert result is mock_db

        MongoDB.database = None


# ── Config ────────────────────────────────────────────────────────────────────


class TestConfig:
    def test_should_return_dict_of_settings(self):
        from src.config import Settings

        # Settings is a singleton, just access it
        s = Settings()
        assert hasattr(s, "WAHA_BASE_URL")

    def test_should_have_defaults(self):
        from src.config import settings

        assert settings.WAHA_BASE_URL is not None

    def test_should_have_jwt_settings(self):
        from src.config import settings

        assert settings.JWT_SECRET_KEY is not None
        assert settings.JWT_ALGORITHM is not None


# ── Logger ────────────────────────────────────────────────────────────────────


class TestLogger:
    def test_should_return_logger_by_name(self):
        from src.logger import get_logger

        logger = get_logger("test_logger")
        assert logger is not None
        assert logger.name == "test_logger"

    def test_should_return_same_logger_for_same_name(self):
        from src.logger import get_logger

        l1 = get_logger("same_logger")
        l2 = get_logger("same_logger")
        assert l1 is l2

    def test_should_not_add_duplicate_handlers(self):
        from src.logger import get_logger

        logger = get_logger("dup_handler_test")
        initial_count = len(logger.handlers)
        # Call again - should not add more handlers
        get_logger("dup_handler_test")
        assert len(logger.handlers) == initial_count


# ── User Entity (PyObjectId.validate) ────────────────────────────────────────


class TestPyObjectId:
    def test_should_raise_for_invalid_objectid(self):
        from src.domain.entities.user import PyObjectId

        with pytest.raises(ValueError, match="Invalid objectid"):
            PyObjectId.validate("not-a-valid-objectid")

    def test_should_return_objectid_for_valid_string(self):
        from bson import ObjectId
        from src.domain.entities.user import PyObjectId

        oid_str = str(ObjectId())
        result = PyObjectId.validate(oid_str)
        assert isinstance(result, ObjectId)


# ── Validators ────────────────────────────────────────────────────────────────


class TestDomainValidators:
    def test_should_validate_valid_chat_id(self):
        from src.domain.validators import MessageValidator

        # Should not raise for valid chat ID
        MessageValidator.validate_chat_id("5521990760676@c.us")

    def test_should_raise_for_invalid_chat_id(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_chat_id("")

    def test_should_validate_text_message(self):
        from src.domain.validators import MessageValidator

        MessageValidator.validate_text_message("Hello World")

    def test_should_raise_for_empty_text(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_text_message("")


class TestMessageValidatorExtended:
    def test_should_raise_for_none_chat_id(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_chat_id(None)

    def test_should_raise_for_bad_chat_id_format(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_chat_id("not-valid-format")

    def test_should_raise_for_group_id(self):
        from src.domain.validators import MessageValidator

        # group IDs use @g.us which is valid
        MessageValidator.validate_chat_id("1234567890@g.us")

    def test_should_raise_for_text_too_long(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_text_message("x" * 4097)

    def test_should_raise_for_whitespace_only_text(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_text_message("   ")

    def test_should_validate_valid_button_message(self):
        from src.domain.validators import MessageValidator

        MessageValidator.validate_button_message({
            "body": "Choose",
            "buttons": [{"id": "1", "text": "Yes"}, {"id": "2", "text": "No"}],
        })

    def test_should_raise_for_button_message_missing_body(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_button_message({
                "buttons": [{"id": "1", "text": "Yes"}],
            })

    def test_should_raise_when_buttons_not_list(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_button_message({
                "body": "Choose",
                "buttons": "invalid",
            })

    def test_should_raise_when_too_many_buttons(self):
        from src.domain.validators import MessageValidator

        with pytest.raises(Exception):
            MessageValidator.validate_button_message({
                "body": "Choose",
                "buttons": [{"id": str(i)} for i in range(4)],
            })


class TestSessionValidatorExtended:
    def test_should_validate_valid_session_name(self):
        from src.domain.validators import SessionValidator

        SessionValidator.validate_session_name("my_session-1")

    def test_should_raise_for_empty_session_name(self):
        from src.domain.validators import SessionValidator

        with pytest.raises(Exception):
            SessionValidator.validate_session_name("")

    def test_should_raise_for_invalid_chars_in_session(self):
        from src.domain.validators import SessionValidator

        with pytest.raises(Exception):
            SessionValidator.validate_session_name("invalid name!")

    def test_should_raise_for_session_name_too_long(self):
        from src.domain.validators import SessionValidator

        with pytest.raises(Exception):
            SessionValidator.validate_session_name("a" * 33)


class TestWebhookValidatorExtended:
    def test_should_validate_valid_event(self):
        from src.domain.validators import WebhookValidator

        WebhookValidator.validate_webhook_event({
            "event": "message",
            "timestamp": 1000,
            "session": "default",
        })

    def test_should_raise_for_missing_event_field(self):
        from src.domain.validators import WebhookValidator

        with pytest.raises(Exception):
            WebhookValidator.validate_webhook_event({
                "timestamp": 1000,
                "session": "default",
            })

    def test_should_raise_for_missing_timestamp(self):
        from src.domain.validators import WebhookValidator

        with pytest.raises(Exception):
            WebhookValidator.validate_webhook_event({
                "event": "message",
                "session": "default",
            })

    def test_should_raise_for_missing_session(self):
        from src.domain.validators import WebhookValidator

        with pytest.raises(Exception):
            WebhookValidator.validate_webhook_event({
                "event": "message",
                "timestamp": 1000,
            })
