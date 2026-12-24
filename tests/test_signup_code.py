"""The secret code that stops strangers creating admin accounts."""

from __future__ import annotations

import pytest
from sqlmodel import select

from ptut_library import database
from ptut_library.models import User
from ptut_library.services.auth_service import register_admin

CODE = "a-long-secret-code"


def _sign_up(session, code: str = "") -> User:
    return register_admin(
        session,
        full_name="New Admin",
        username="newadmin",
        password="testpass123",
        confirm_password="testpass123",
        signup_code=code,
    )


@pytest.mark.parametrize("wrong_code", ["", "wrong", CODE.upper(), "غلط"])
def test_wrong_code_is_rejected(session, monkeypatch, wrong_code):
    monkeypatch.setenv("SIGNUP_CODE", CODE)
    with pytest.raises(ValueError, match="not correct"):
        _sign_up(session, wrong_code)
    assert session.exec(select(User)).all() == []


def test_correct_code_creates_the_account(session, monkeypatch):
    monkeypatch.setenv("SIGNUP_CODE", CODE)
    assert _sign_up(session, CODE).username == "newadmin"


def test_code_is_optional_on_a_local_database(session, monkeypatch):
    monkeypatch.delenv("SIGNUP_CODE", raising=False)
    monkeypatch.setattr(database, "IS_SQLITE", True)
    assert _sign_up(session).username == "newadmin"


def test_online_database_without_a_code_closes_signup(session, monkeypatch):
    monkeypatch.delenv("SIGNUP_CODE", raising=False)
    monkeypatch.setattr(database, "IS_SQLITE", False)
    with pytest.raises(ValueError, match="closed"):
        _sign_up(session, "anything")
