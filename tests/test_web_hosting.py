"""Online hosting: finding pages, database addresses, and login checks on actions."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import ptut_library
from ptut_library.database import normalize_database_url
from ptut_library.web_hosting import find_page_file

STATES_DIR = Path(ptut_library.__file__).parent / "states"
LOGIN_CHECKS = ("sync_session", "require_admin", "require_authenticated", "get_user_by_token")


@pytest.fixture
def site(tmp_path) -> Path:
    root = tmp_path / "site"
    for name in ("index.html", "login/index.html", "students/index.html",
                 "students/[student_id]/index.html", "_next/app.js"):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(name, encoding="utf-8")
    (tmp_path / "secret.txt").write_text("private", encoding="utf-8")
    return root


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("/", "index.html"),
        ("/login", "login/index.html"),
        ("/login/", "login/index.html"),
        ("/students", "students/index.html"),
        ("/students/12/", "students/[student_id]/index.html"),
        ("/_next/app.js", "_next/app.js"),
    ],
)
def test_address_opens_the_matching_page(site, address, expected):
    assert find_page_file(site, address).read_text(encoding="utf-8") == expected


@pytest.mark.parametrize("address", ["/missing", "/../secret.txt", "/login/../../secret.txt", "/students/1/2"])
def test_unknown_and_unsafe_addresses_are_refused(site, address):
    assert find_page_file(site, address) is None


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("", "sqlite:///./ptut_library.db"),
    ],
)
def test_database_address_is_normalized(given, expected):
    assert normalize_database_url(given) == expected


def test_every_action_that_uses_the_database_checks_the_login():
    """Anyone online can trigger these actions, so hiding a button is not enough."""
    unprotected = []
    for file in STATES_DIR.glob("*_state.py"):
        if file.name == "auth_state.py":  # login and sign-up must work without a session
            continue
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or node.name.startswith("_"):
                continue
            source = ast.unparse(node)
            uses_database = any(k in source for k in ("get_session(", "self._reload", "self._update", "self._build"))
            if uses_database and not any(check in source for check in LOGIN_CHECKS):
                unprotected.append(f"{file.name}: {node.name}")
    assert unprotected == []
