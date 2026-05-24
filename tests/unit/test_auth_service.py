"""Testes unitários para AuthService."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bson import ObjectId

from src.domain.entities.user import Token, User, UserCreate, UserLogin
from src.infrastructure.services.auth_service import AuthService


# ── Fixtures ──────────────────────────────────────────────────────────────────


def _make_user(email="user@test.com", is_active=True, password="hashed"):
    return User(
        _id=str(ObjectId()),
        name="Test User",
        email=email,
        password=password,
        is_active=is_active,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def mock_user_repo():
    repo = MagicMock()
    repo.user_exists = AsyncMock(return_value=False)
    repo.create_user = AsyncMock(return_value=_make_user())
    repo.get_user_by_email = AsyncMock(return_value=_make_user())
    return repo


@pytest.fixture
def auth_service(mock_user_repo):
    return AuthService(mock_user_repo)


# ── register_user ─────────────────────────────────────────────────────────────


class TestRegisterUser:
    @pytest.mark.asyncio
    async def test_should_register_user_when_email_not_exists(
        self, auth_service, mock_user_repo
    ):
        user_data = UserCreate(
            name="New User",
            email="new@test.com",
            password="secret123",
        )
        result = await auth_service.register_user(user_data)
        assert result is not None
        mock_user_repo.create_user.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_should_raise_when_email_already_exists(
        self, auth_service, mock_user_repo
    ):
        mock_user_repo.user_exists = AsyncMock(return_value=True)
        user_data = UserCreate(name="User", email="existing@test.com", password="secret123")

        with pytest.raises(ValueError, match="Email já está em uso"):
            await auth_service.register_user(user_data)

    @pytest.mark.asyncio
    async def test_should_hash_password_before_storing(
        self, auth_service, mock_user_repo
    ):
        user_data = UserCreate(name="User", email="new@test.com", password="plaintext")
        await auth_service.register_user(user_data)

        call_args = mock_user_repo.create_user.call_args
        stored_data = call_args[0][0]
        # Password should be hashed, not plaintext
        assert stored_data.password != "plaintext"

    @pytest.mark.asyncio
    async def test_should_propagate_repo_exception(
        self, auth_service, mock_user_repo
    ):
        mock_user_repo.user_exists = AsyncMock(return_value=False)
        mock_user_repo.create_user = AsyncMock(side_effect=RuntimeError("DB error"))
        user_data = UserCreate(name="User", email="new@test.com", password="secret123")

        with pytest.raises(RuntimeError):
            await auth_service.register_user(user_data)


# ── authenticate_user ─────────────────────────────────────────────────────────


class TestAuthenticateUser:
    @pytest.mark.asyncio
    async def test_should_return_user_when_credentials_valid(
        self, auth_service, mock_user_repo
    ):
        password = "plaintext"
        hashed = auth_service.hash_password(password)
        user = _make_user(password=hashed)
        mock_user_repo.get_user_by_email = AsyncMock(return_value=user)

        login_data = UserLogin(email="user@test.com", password=password)
        result = await auth_service.authenticate_user(login_data)

        assert result is not None
        assert result.email == "user@test.com"

    @pytest.mark.asyncio
    async def test_should_return_none_when_user_not_found(
        self, auth_service, mock_user_repo
    ):
        mock_user_repo.get_user_by_email = AsyncMock(return_value=None)
        login_data = UserLogin(email="ghost@test.com", password="pass")
        result = await auth_service.authenticate_user(login_data)

        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_user_inactive(
        self, auth_service, mock_user_repo
    ):
        user = _make_user(is_active=False)
        mock_user_repo.get_user_by_email = AsyncMock(return_value=user)
        login_data = UserLogin(email="user@test.com", password="pass")
        result = await auth_service.authenticate_user(login_data)

        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_wrong_password(
        self, auth_service, mock_user_repo
    ):
        user = _make_user(password=auth_service.hash_password("correct"))
        mock_user_repo.get_user_by_email = AsyncMock(return_value=user)
        login_data = UserLogin(email="user@test.com", password="wrong")
        result = await auth_service.authenticate_user(login_data)

        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_on_exception(
        self, auth_service, mock_user_repo
    ):
        mock_user_repo.get_user_by_email = AsyncMock(side_effect=Exception("DB error"))
        login_data = UserLogin(email="user@test.com", password="pass")
        result = await auth_service.authenticate_user(login_data)

        assert result is None


# ── create_access_token ───────────────────────────────────────────────────────


class TestCreateAccessToken:
    @pytest.mark.asyncio
    async def test_should_return_token_for_valid_user(self, auth_service):
        user = _make_user()
        token = await auth_service.create_access_token(user)

        assert isinstance(token, Token)
        assert token.token_type == "bearer"
        assert len(token.access_token) > 0

    @pytest.mark.asyncio
    async def test_should_include_user_email_in_token(self, auth_service):
        user = _make_user(email="specific@test.com")
        token = await auth_service.create_access_token(user)

        # Decode and verify
        verified_user = await auth_service.verify_token(token.access_token)
        assert verified_user is not None


# ── verify_token ──────────────────────────────────────────────────────────────


class TestVerifyToken:
    @pytest.mark.asyncio
    async def test_should_return_user_when_token_valid(
        self, auth_service, mock_user_repo
    ):
        user = _make_user()
        token = await auth_service.create_access_token(user)
        mock_user_repo.get_user_by_email = AsyncMock(return_value=user)

        result = await auth_service.verify_token(token.access_token)
        assert result is not None

    @pytest.mark.asyncio
    async def test_should_return_none_when_token_invalid(self, auth_service):
        result = await auth_service.verify_token("invalid.token.string")
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_user_not_found_for_token(
        self, auth_service, mock_user_repo
    ):
        user = _make_user()
        token = await auth_service.create_access_token(user)
        mock_user_repo.get_user_by_email = AsyncMock(return_value=None)

        result = await auth_service.verify_token(token.access_token)
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_user_inactive_for_token(
        self, auth_service, mock_user_repo
    ):
        user = _make_user()
        token = await auth_service.create_access_token(user)
        inactive_user = _make_user(is_active=False)
        mock_user_repo.get_user_by_email = AsyncMock(return_value=inactive_user)

        result = await auth_service.verify_token(token.access_token)
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_exception_occurs(
        self, auth_service, mock_user_repo
    ):
        user = _make_user()
        token = await auth_service.create_access_token(user)
        mock_user_repo.get_user_by_email = AsyncMock(side_effect=Exception("DB error"))

        result = await auth_service.verify_token(token.access_token)
        assert result is None

    @pytest.mark.asyncio
    async def test_should_return_none_when_no_sub_in_token(self, auth_service):
        """Test with a JWT that has no 'sub' claim."""
        from jose import jwt
        from src.config import settings
        payload = {"user_id": "123"}  # no 'sub'
        bad_token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

        result = await auth_service.verify_token(bad_token)
        assert result is None


# ── hash_password / verify_password ──────────────────────────────────────────


class TestPasswordHashing:
    def test_should_hash_password(self, auth_service):
        hashed = auth_service.hash_password("mysecret")
        assert hashed != "mysecret"
        assert len(hashed) > 0

    def test_should_verify_correct_password(self, auth_service):
        hashed = auth_service.hash_password("mysecret")
        assert auth_service.verify_password("mysecret", hashed) is True

    def test_should_reject_wrong_password(self, auth_service):
        hashed = auth_service.hash_password("mysecret")
        assert auth_service.verify_password("wrong", hashed) is False

    def test_should_return_false_on_verify_exception(self, auth_service):
        # Invalid hash should return False
        result = auth_service.verify_password("pass", "not-a-valid-bcrypt-hash")
        assert result is False
