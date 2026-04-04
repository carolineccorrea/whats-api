"""Testes do caso de uso SendMessage com serviço mockado."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.application.use_cases.send_message import SendMessageUseCase


@pytest.fixture
def message_service() -> MagicMock:
    svc = MagicMock()
    svc.send_text = AsyncMock(return_value={"ok": True})
    svc.send_image = AsyncMock(return_value={"ok": True})
    svc.send_file = AsyncMock(return_value={"ok": True})
    svc.send_voice = AsyncMock(return_value={"ok": True})
    svc.send_video = AsyncMock(return_value={"ok": True})
    svc.send_location = AsyncMock(return_value={"ok": True})
    svc.send_contact = AsyncMock(return_value={"ok": True})
    svc.send_link = AsyncMock(return_value={"ok": True})
    svc.send_buttons = AsyncMock(return_value={"ok": True})
    svc.send_list = AsyncMock(return_value={"ok": True})
    return svc


@pytest.mark.asyncio
async def test_should_delegate_send_text_when_called(
    message_service: MagicMock,
) -> None:
    uc = SendMessageUseCase(message_service)
    out = await uc.send_text("s1", "c1", "hi")
    message_service.send_text.assert_awaited_once_with("s1", "c1", "hi")
    assert out == {"ok": True}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "method,args",
    [
        ("send_image", ("s", "c", {"url": "x"})),
        ("send_file", ("s", "c", {"url": "f"})),
        ("send_voice", ("s", "c", {"url": "v"})),
        ("send_video", ("s", "c", {"url": "v"})),
        ("send_location", ("s", {"lat": 0, "lng": 0})),
        ("send_contact", ("s", {"name": "n"})),
        ("send_link", ("s", {"url": "u"})),
        ("send_buttons", ("s", {"buttons": []})),
        ("send_list", ("s", {"sections": []})),
    ],
)
async def test_should_delegate_send_variants_when_called(
    message_service: MagicMock,
    method: str,
    args: tuple,
) -> None:
    uc = SendMessageUseCase(message_service)
    fn = getattr(uc, method)
    await fn(*args)
    getattr(message_service, method).assert_awaited_once()
