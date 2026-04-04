"""Testes para normalização de chatId alinhada à WAHA."""

import pytest

from src.domain.utils.waha_chat_id import normalize_waha_chat_id


def test_should_append_c_us_when_only_digits() -> None:
    assert normalize_waha_chat_id("5521998765432") == "5521998765432@c.us"


def test_should_strip_plus_when_digits() -> None:
    assert normalize_waha_chat_id("+5521998765432") == "5521998765432@c.us"


def test_should_passthrough_when_c_us() -> None:
    assert normalize_waha_chat_id("5521998765432@c.us") == "5521998765432@c.us"


def test_should_passthrough_when_group() -> None:
    gid = "120363341156937299@g.us"
    assert normalize_waha_chat_id(gid) == gid


def test_should_convert_s_whatsapp_net_to_c_us() -> None:
    assert normalize_waha_chat_id("5521998765432@s.whatsapp.net") == "5521998765432@c.us"


def test_should_reject_empty() -> None:
    with pytest.raises(ValueError, match="vazio"):
        normalize_waha_chat_id("")


def test_should_reject_invalid_token() -> None:
    with pytest.raises(ValueError, match="Informe apenas"):
        normalize_waha_chat_id("not-a-phone")
