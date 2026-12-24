"""Authentication, multi-admin registration, bcrypt hashing, and server-side RBAC."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from sqlmodel import Session, delete, func, select

from ptut_library import database
from ptut_library.models import AuthSession, Student, User, UserRole

SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "24"))
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{3,40}$")
MIN_PASSWORD_LENGTH = 8


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt with a fresh salt."""
    encoded = plain_password.encode("utf-8")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify bcrypt or imported Node scrypt password hashes."""
    if not plain_password or not password_hash:
        return False
    if password_hash.startswith("scrypt$"):
        try:
            _, salt_hex, expected_hex = password_hash.split("$", 2)
            actual = hashlib.scrypt(
                plain_password.encode("utf-8"),
                salt=bytes.fromhex(salt_hex),
                n=16384,
                r=8,
                p=1,
                dklen=64,
                maxmem=64 * 1024 * 1024,
            )
            return hmac.compare_digest(actual.hex(), expected_hex)
        except (ValueError, TypeError):
            return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def _hash_token(raw_token: str) -> str:
    """Return SHA-256 hex digest of an opaque session token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _as_utc(dt: datetime) -> datetime:
    """Normalize SQLite naive datetimes back to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_username(raw: str) -> str:
    """Normalize a username for case-insensitive uniqueness."""
    return raw.strip().lower()


def signup_code_required() -> bool:
    """Require a code when one is set, and always when using an online database."""
    return bool(os.getenv("SIGNUP_CODE", "").strip()) or not database.IS_SQLITE


def check_signup_code(provided: str) -> None:
    """Reject sign-ups that do not know the secret code from the SIGNUP_CODE setting."""
    if not signup_code_required():
        return
    expected = os.getenv("SIGNUP_CODE", "").strip()
    if not expected:
        raise ValueError("Sign-up is closed because no sign-up code has been set.")
    if not hmac.compare_digest(provided.strip().encode(), expected.encode()):
        raise ValueError("The sign-up code is not correct.")


def register_admin(
    session: Session,
    *,
    full_name: str,
    username: str,
    password: str,
    confirm_password: str,
    signup_code: str = "",
) -> User:
    """Create a new unique Admin account."""
    check_signup_code(signup_code)
    cleaned_name = full_name.strip()
    cleaned_username = normalize_username(username)

    if not cleaned_name:
        raise ValueError("Full name is required.")
    if not cleaned_username:
        raise ValueError("Username is required.")
    if not USERNAME_PATTERN.match(cleaned_username):
        raise ValueError(
            "Username must be 3–40 characters using letters, numbers, dots, underscores, or hyphens."
        )
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if password != confirm_password:
        raise ValueError("Passwords do not match.")

    existing = session.exec(
        select(User).where(func.lower(User.username) == cleaned_username)
    ).first()
    if existing is not None:
        raise ValueError(f"Username '{cleaned_username}' is already taken.")

    admin = User(
        username=cleaned_username,
        email=None,
        full_name=cleaned_name,
        password_hash=hash_password(password),
        role=UserRole.ADMIN,
        is_active=True,
    )
    session.add(admin)
    session.commit()
    session.refresh(admin)
    return admin


def create_session_token(session: Session, user_id: int) -> str:
    """Create a server-side session record and return the raw opaque token."""
    raw_token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=SESSION_TTL_HOURS)
    record = AuthSession(
        token_hash=_hash_token(raw_token),
        user_id=user_id,
        expires_at=expires_at,
    )
    session.add(record)
    session.commit()
    return raw_token


def authenticate_user(session: Session, username: str, password: str) -> Optional[User]:
    """Authenticate an active Admin account by unique username and bcrypt password hash."""
    cleaned = normalize_username(username)
    if not cleaned or not password:
        return None

    user = session.exec(
        select(User).where(func.lower(User.username) == cleaned)
    ).first()
    if user is None or not user.is_active or user.role != UserRole.ADMIN:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def get_user_by_token(session: Session, raw_token: str) -> Optional[User]:
    """Resolve an active, unexpired User from a raw session token."""
    if not raw_token:
        return None
    digest = _hash_token(raw_token)
    auth_session = session.exec(
        select(AuthSession).where(AuthSession.token_hash == digest)
    ).first()
    if auth_session is None:
        return None

    if _as_utc(auth_session.expires_at) <= datetime.now(timezone.utc):
        session.delete(auth_session)
        session.commit()
        return None

    user = session.get(User, auth_session.user_id)
    if user is None or not user.is_active:
        return None
    return user


def revoke_session_token(session: Session, raw_token: str) -> None:
    """Invalidate a server-side session token."""
    if not raw_token:
        return
    digest = _hash_token(raw_token)
    session.exec(delete(AuthSession).where(AuthSession.token_hash == digest))
    session.commit()


def require_authenticated(session: Session, raw_token: str) -> User:
    """Enforce valid server session; raises PermissionError otherwise."""
    user = get_user_by_token(session, raw_token)
    if user is None:
        raise PermissionError("Your session has expired. Please sign in again.")
    return user


def require_admin(session: Session, raw_token: str) -> User:
    """Enforce Admin/Librarian role strictly on the server."""
    user = require_authenticated(session, raw_token)
    if user.role != UserRole.ADMIN:
        raise PermissionError("Librarian / Admin access is required for this action.")
    return user


def get_student_for_user(session: Session, user: User) -> Optional[Student]:
    """Return the linked Student profile if one exists."""
    if user.id is None:
        return None
    return session.exec(select(Student).where(Student.user_id == user.id)).first()

