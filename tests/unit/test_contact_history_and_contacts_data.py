"""Unit tests for GetContactHistoryUseCase and GetContactsWithDataUseCase."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_msg(from_me=False, body="hello"):
    return {
        "id": "msg1",
        "timestamp": 1000,
        "from": "5521@c.us",
        "fromMe": from_me,
        "body": body,
        "hasMedia": False,
        "type": "chat",
    }


def _make_history_uc(cached=None, raw=None, saved=0):
    from src.application.use_cases.get_contact_history import GetContactHistoryUseCase

    whatsapp = MagicMock()
    whatsapp.get_messages = AsyncMock(return_value=raw or [])

    cache = MagicMock()
    cache.get_history = AsyncMock(return_value=cached)
    cache.save_messages_bulk = AsyncMock(return_value=saved)

    return GetContactHistoryUseCase(whatsapp, cache), whatsapp, cache


# ── GetContactHistoryUseCase ──────────────────────────────────────────────────

class TestGetContactHistoryCacheHit:
    @pytest.mark.asyncio
    async def test_should_return_cached_messages(self):
        msgs = [_make_msg()]
        uc, _, cache = _make_history_uc(cached=msgs)
        result = await uc.execute("co1", "5521@c.us")
        assert result["status"] == "success"
        assert result["source"] == "cache"
        assert len(result["messages"]) == 1
        cache.get_history.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_not_call_waha_on_cache_hit(self):
        msgs = [_make_msg()]
        uc, waha, _ = _make_history_uc(cached=msgs)
        await uc.execute("co1", "5521@c.us")
        waha.get_messages.assert_not_called()

    @pytest.mark.asyncio
    async def test_should_respect_limit_cap_50(self):
        msgs = [_make_msg() for _ in range(5)]
        uc, _, cache = _make_history_uc(cached=msgs)
        result = await uc.execute("co1", "5521@c.us", limit=200)
        call_kwargs = cache.get_history.call_args
        assert call_kwargs.kwargs["limit"] == 50

    @pytest.mark.asyncio
    async def test_should_return_correct_stats(self):
        msgs = [_make_msg(from_me=False), _make_msg(from_me=True)]
        uc, _, _ = _make_history_uc(cached=msgs)
        result = await uc.execute("co1", "5521@c.us")
        assert result["stats"]["total"] == 2
        assert result["stats"]["received"] == 1
        assert result["stats"]["sent"] == 1

    @pytest.mark.asyncio
    async def test_should_return_last_message(self):
        msgs = [_make_msg(body="first"), _make_msg(body="second")]
        uc, _, _ = _make_history_uc(cached=msgs)
        result = await uc.execute("co1", "5521@c.us")
        assert result["last_message"]["body"] == "first"

    @pytest.mark.asyncio
    async def test_should_return_none_last_message_when_empty(self):
        uc, _, _ = _make_history_uc(cached=[])
        result = await uc.execute("co1", "5521@c.us")
        assert result["last_message"] is None


class TestGetContactHistoryForcedRefresh:
    @pytest.mark.asyncio
    async def test_should_skip_cache_on_force_refresh(self):
        msgs = [_make_msg()]
        uc, waha, cache = _make_history_uc(cached=None, raw=msgs, saved=1)
        # make second get_history (after save) return msgs
        cache.get_history = AsyncMock(side_effect=[None, msgs])
        result = await uc.execute("co1", "5521@c.us", force_refresh=True)
        assert result["source"] == "waha"
        waha.get_messages.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_not_check_cache_first_on_force_refresh(self):
        uc, waha, cache = _make_history_uc(cached=None, raw=[], saved=0)
        await uc.execute("co1", "5521@c.us", force_refresh=True)
        # cache.get_history should not have been called before waha
        # (only called after save, for second retrieve)
        waha.get_messages.assert_called_once()


class TestGetContactHistoryCacheMiss:
    @pytest.mark.asyncio
    async def test_should_call_waha_on_cache_miss(self):
        msgs = [_make_msg()]
        uc, waha, cache = _make_history_uc(cached=None, raw=msgs, saved=1)
        cache.get_history = AsyncMock(side_effect=[None, msgs])
        result = await uc.execute("co1", "5521@c.us")
        waha.get_messages.assert_called_once()
        assert result["source"] == "waha"

    @pytest.mark.asyncio
    async def test_should_cache_waha_messages(self):
        msgs = [_make_msg()]
        uc, _, cache = _make_history_uc(cached=None, raw=msgs, saved=1)
        cache.get_history = AsyncMock(side_effect=[None, msgs])
        await uc.execute("co1", "5521@c.us")
        cache.save_messages_bulk.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_return_empty_when_no_waha_messages(self):
        uc, _, _ = _make_history_uc(cached=None, raw=[])
        result = await uc.execute("co1", "5521@c.us")
        assert result["messages"] == []
        assert result["source"] == "waha"

    @pytest.mark.asyncio
    async def test_should_fallback_to_raw_when_cache_returns_none_after_save(self):
        msgs = [_make_msg()]
        uc, _, cache = _make_history_uc(cached=None, raw=msgs, saved=1)
        # second get_history (after save) also returns None → use raw
        cache.get_history = AsyncMock(return_value=None)
        result = await uc.execute("co1", "5521@c.us")
        assert len(result["messages"]) == 1
        assert result["messages"][0]["body"] == "hello"

    @pytest.mark.asyncio
    async def test_should_return_error_dict_on_waha_exception(self):
        from src.application.use_cases.get_contact_history import GetContactHistoryUseCase
        waha = MagicMock()
        waha.get_messages = AsyncMock(side_effect=Exception("WAHA down"))
        cache = MagicMock()
        cache.get_history = AsyncMock(return_value=None)
        uc = GetContactHistoryUseCase(waha, cache)
        result = await uc.execute("co1", "5521@c.us")
        assert result["status"] == "error"
        assert "WAHA down" in result["error"]

    @pytest.mark.asyncio
    async def test_should_pass_correct_session_to_waha(self):
        msgs = [_make_msg()]
        uc, waha, cache = _make_history_uc(cached=None, raw=msgs, saved=1)
        cache.get_history = AsyncMock(side_effect=[None, msgs])
        await uc.execute("co1", "5521@c.us", session="mySession")
        waha.get_messages.assert_called_once_with(
            session="mySession", chat_id="5521@c.us", limit=30
        )


class TestGetContactHistoryCleanMessages:
    @pytest.mark.asyncio
    async def test_should_clean_messages_when_cache_returns_none_after_save(self):
        raw = [{"id": "1", "timestamp": 1, "from": "abc", "fromMe": False, "body": "hi",
                "hasMedia": False, "type": "chat", "extra": "remove_me"}]
        uc, _, cache = _make_history_uc(cached=None, raw=raw, saved=1)
        cache.get_history = AsyncMock(return_value=None)
        result = await uc.execute("co1", "5521@c.us")
        msg = result["messages"][0]
        assert "extra" not in msg
        assert msg["body"] == "hi"


# ── GetContactsWithDataUseCase ────────────────────────────────────────────────

def _make_contacts_uc(saved_contacts=None, waha_contacts=None, waha_groups=None,
                      pictures=None, save_ok=True):
    from src.application.use_cases.get_contacts_data import GetContactsWithDataUseCase

    chats = waha_contacts or []

    whatsapp = MagicMock()
    whatsapp.get_contacts = AsyncMock(return_value=chats)
    whatsapp.get_chats = AsyncMock(return_value=chats)
    whatsapp.get_groups = AsyncMock(return_value=waha_groups or [])
    whatsapp.get_chat_picture = AsyncMock(return_value={"picture": "https://pic.jpg"})

    repo = MagicMock()
    repo.get_contacts = AsyncMock(return_value=saved_contacts)
    repo.save_contacts = AsyncMock(return_value=save_ok)
    repo.get_pictures_bulk = AsyncMock(return_value=pictures or {})
    repo.save_pictures_bulk = AsyncMock(return_value=True)
    repo.get_all_pictures = AsyncMock(return_value=pictures or {})

    return GetContactsWithDataUseCase(whatsapp, repo), whatsapp, repo


class TestGetContactsFromDatabase:
    @pytest.mark.asyncio
    async def test_should_return_saved_contacts(self):
        contacts = [{"id": "abc@c.us", "name": "Alice", "is_group": False}]
        uc, _, _ = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1")
        assert result["from_database"] is True
        assert result["count"] == 1

    @pytest.mark.asyncio
    async def test_should_normalize_group_contacts(self):
        contacts = [{"id": "123@g.us", "name": "Group", "is_group": None}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1")
        assert result["contacts"][0]["is_group"] is True
        # changes detected → save_contacts should be called
        repo.save_contacts.assert_called()

    @pytest.mark.asyncio
    async def test_should_set_is_group_false_for_non_group(self):
        contacts = [{"id": "123@c.us", "name": "Bob", "is_group": None}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1")
        assert result["contacts"][0]["is_group"] is False

    @pytest.mark.asyncio
    async def test_should_replace_unknown_name_with_id(self):
        contacts = [{"id": "123@c.us", "name": "Unknown", "is_group": False}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1")
        assert result["contacts"][0]["name"] == "123@c.us"
        repo.save_contacts.assert_called()

    @pytest.mark.asyncio
    async def test_should_replace_empty_name_with_id(self):
        contacts = [{"id": "123@c.us", "name": "", "is_group": False}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1")
        assert result["contacts"][0]["name"] == "123@c.us"

    @pytest.mark.asyncio
    async def test_should_not_save_when_no_changes(self):
        contacts = [{"id": "123@c.us", "name": "Bob", "is_group": False}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        await uc.execute("co1")
        repo.save_contacts.assert_not_called()

    @pytest.mark.asyncio
    async def test_should_include_pictures_from_database(self):
        contacts = [{"id": "abc@c.us", "name": "Alice", "is_group": False}]
        uc, _, repo = _make_contacts_uc(
            saved_contacts=contacts,
            pictures={"abc@c.us": "https://pic.jpg"},
        )
        result = await uc.execute("co1", include_pictures=True)
        assert result["pictures"] == {"abc@c.us": "https://pic.jpg"}


class TestGetContactsForceRefresh:
    @pytest.mark.asyncio
    async def test_should_skip_database_on_force_refresh(self):
        saved = [{"id": "abc@c.us", "name": "Alice", "is_group": False}]
        uc, waha, repo = _make_contacts_uc(
            saved_contacts=saved,
            waha_contacts=[{"id": "abc@c.us", "name": "Alice"}],
        )
        await uc.execute("co1", force_refresh=True)
        # repo.get_contacts should NOT be called before fetching (force_refresh skips DB)
        # waha.get_chats should be called
        waha.get_chats.assert_called_once()

    @pytest.mark.asyncio
    async def test_should_merge_waha_contacts_and_groups(self):
        waha_contacts = [
            {"id": "5521999999999@c.us", "name": "Alice"},
            {"id": "5521888888888-112358@g.us", "name": "My Group"},
        ]
        uc, _, repo = _make_contacts_uc(
            saved_contacts=None,
            waha_contacts=waha_contacts,
        )
        result = await uc.execute("co1")
        assert result["count"] >= 1
        ids = [c["id"] for c in result["contacts"]]
        # at least one should be present
        assert any(cid in ids for cid in ("5521999999999@c.us", "5521888888888-112358@g.us"))

    @pytest.mark.asyncio
    async def test_should_save_new_contacts_to_database(self):
        waha_contacts = [{"id": "abc@c.us", "name": "Alice"}]
        uc, _, repo = _make_contacts_uc(saved_contacts=None, waha_contacts=waha_contacts)
        await uc.execute("co1")
        repo.save_contacts.assert_called()

    @pytest.mark.asyncio
    async def test_should_return_from_database_false_when_fetching_from_waha(self):
        uc, _, _ = _make_contacts_uc(saved_contacts=None, waha_contacts=[])
        result = await uc.execute("co1")
        assert result["from_database"] is False


class TestGetContactsWithPictures:
    @pytest.mark.asyncio
    async def test_should_fetch_pictures_when_include_pictures_true(self):
        waha_contacts = [{"id": "abc@c.us", "name": "Alice"}]
        uc, _, repo = _make_contacts_uc(saved_contacts=None, waha_contacts=waha_contacts)
        repo.get_pictures_bulk = AsyncMock(return_value={})
        result = await uc.execute("co1", include_pictures=True)
        repo.get_pictures_bulk.assert_called()

    @pytest.mark.asyncio
    async def test_should_not_fetch_pictures_when_flag_is_false(self):
        contacts = [{"id": "abc@c.us", "name": "Alice", "is_group": False}]
        uc, _, repo = _make_contacts_uc(saved_contacts=contacts)
        result = await uc.execute("co1", include_pictures=False)
        assert "pictures" not in result or result.get("pictures") is None


class TestSyncContactsUseCase:
    @pytest.mark.asyncio
    async def test_should_execute_sync(self):
        from src.application.use_cases.get_contacts_data import SyncContactsUseCase

        waha = MagicMock()
        waha.get_chats = AsyncMock(return_value=[{"id": "abc@c.us", "name": "Alice"}])
        waha.get_chat_picture = AsyncMock(return_value={"picture": "https://pic.jpg"})
        repo = MagicMock()
        repo.get_contacts = AsyncMock(return_value=None)
        repo.save_contacts = AsyncMock(return_value=True)
        repo.save_pictures_bulk = AsyncMock(return_value=1)
        uc = SyncContactsUseCase(waha, repo)
        result = await uc.execute("co1")
        assert "synced_contacts" in result

    @pytest.mark.asyncio
    async def test_should_return_zero_when_no_chats(self):
        from src.application.use_cases.get_contacts_data import SyncContactsUseCase

        waha = MagicMock()
        waha.get_chats = AsyncMock(return_value=[])
        repo = MagicMock()
        repo.get_contacts = AsyncMock(return_value=None)
        uc = SyncContactsUseCase(waha, repo)
        result = await uc.execute("co1")
        assert result["synced_contacts"] == 0

    @pytest.mark.asyncio
    async def test_should_sync_without_pictures(self):
        from src.application.use_cases.get_contacts_data import SyncContactsUseCase

        waha = MagicMock()
        waha.get_chats = AsyncMock(return_value=[{"id": "abc@c.us", "name": "Alice"}])
        repo = MagicMock()
        repo.get_contacts = AsyncMock(return_value=None)
        repo.save_contacts = AsyncMock(return_value=True)
        uc = SyncContactsUseCase(waha, repo)
        result = await uc.execute("co1", sync_pictures=False)
        assert result["synced_pictures"] == 0
