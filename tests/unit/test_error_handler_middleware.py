"""Testes do middleware global de erros."""

import json
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from starlette.responses import JSONResponse

from src.domain.errors import ValidationError, WAHAError
from src.middleware.error_handler import error_handler


@pytest.fixture
def app_with_handler() -> FastAPI:
    app = FastAPI()

    @app.middleware("http")
    async def wrap(request: Request, call_next):
        return await error_handler(request, call_next)

    @app.get("/validation")
    async def _validation():
        raise ValidationError("campo inválido", "x", 1)

    @app.get("/waha")
    async def _waha():
        raise WAHAError("falha WAHA", status_code=503, details={"k": "v"})

    @app.get("/json-decode")
    async def _json_decode():
        raise json.JSONDecodeError("msg", "doc", 0)

    @app.get("/unexpected")
    async def _unexpected():
        raise RuntimeError('400: {"message": "nested"}')

    return app


def test_should_return_400_when_validation_error(app_with_handler: FastAPI) -> None:
    client = TestClient(app_with_handler)
    response = client.get("/validation")
    assert response.status_code == 400
    payload = response.json()
    assert payload["error"] == "Validation Error"
    assert payload["details"]["field"] == "x"


def test_should_return_waha_status_when_waha_error(app_with_handler: FastAPI) -> None:
    client = TestClient(app_with_handler)
    response = client.get("/waha")
    assert response.status_code == 503
    assert "WAHA" in response.json()["error"]


def test_should_return_400_when_json_decode_error(app_with_handler: FastAPI) -> None:
    client = TestClient(app_with_handler)
    response = client.get("/json-decode")
    assert response.status_code == 400
    assert "JSON" in response.json()["error"]


def test_should_return_500_when_unexpected_error(app_with_handler: FastAPI) -> None:
    client = TestClient(app_with_handler)
    response = client.get("/unexpected")
    assert response.status_code == 500
    body = response.json()
    assert "erro" in body["error"].lower() or "interno" in body["message"].lower()


@pytest.mark.asyncio
async def test_should_skip_http_middleware_when_websocket_scope() -> None:
    seen = {"ok": False}

    async def call_next(_request: Request):
        seen["ok"] = True
        return JSONResponse({"ok": True})

    req = MagicMock(spec=Request)
    req.scope = {"type": "websocket"}

    resp = await error_handler(req, call_next)
    assert seen["ok"] is True
    assert resp.status_code == 200
