"""Testes das exceções de domínio."""

import pytest

from src.domain.errors import (
    WAHAError,
    WAHAChatError,
    WAHAMessageError,
    WAHAConnectionError,
    ValidationError,
    WAHASessionError,
)


def test_should_carry_attributes_when_waha_error_raised() -> None:
    err = WAHAError("msg", status_code=502, details={"a": 1})
    assert err.message == "msg"
    assert err.status_code == 502
    assert err.details == {"a": 1}
    assert str(err) == "msg"


@pytest.mark.parametrize(
    "exc_type",
    [WAHASessionError, WAHAMessageError, WAHAChatError, WAHAConnectionError],
)
def test_should_inherit_waha_error_when_subclass_used(exc_type: type[WAHAError]) -> None:
    err = exc_type("x")
    assert isinstance(err, WAHAError)
    assert err.status_code == 500


def test_should_set_validation_fields_when_validation_error_raised() -> None:
    err = ValidationError("invalid", field="phone", value="abc")
    assert err.status_code == 400
    assert err.details["field"] == "phone"
    assert err.details["value"] == "abc"
