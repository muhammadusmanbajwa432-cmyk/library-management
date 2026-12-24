"""Database engine, session management, and SQLite/PostgreSQL setup."""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from dotenv import load_dotenv
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine, select

from ptut_library.models import LibrarySettings

load_dotenv()

DEFAULT_DATABASE_URL = "sqlite:///./ptut_library.db"


def normalize_database_url(url: str) -> str:
    """Let addresses copied from Neon or similar services work with the psycopg driver."""
    cleaned = url.strip() or DEFAULT_DATABASE_URL
    for prefix in ("postgresql://", "postgres://"):
        if cleaned.startswith(prefix):
            return "postgresql+psycopg://" + cleaned[len(prefix):]
    return cleaned


DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL", ""))
IS_SQLITE = DATABASE_URL.startswith("sqlite")

# Neon shares connections between users, which does not suit prepared statements.
_connect_args = {"check_same_thread": False} if IS_SQLITE else {"prepare_threshold": None}

engine: Engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    connect_args=_connect_args,
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enforce foreign-key constraints on SQLite to match PostgreSQL behavior."""
    if IS_SQLITE:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


@contextmanager
def get_session() -> Iterator[Session]:
    """Provide a transactional SQLModel session with clean rollback on error."""
    with Session(engine, expire_on_commit=False) as session:
        try:
            yield session
        except Exception:
            session.rollback()
            raise


def ensure_default_settings(session: Session) -> LibrarySettings:
    """Guarantee singleton row id=1 exists in library_settings."""
    settings = session.get(LibrarySettings, 1)
    if settings is None:
        settings = LibrarySettings(id=1)
        session.add(settings)
        session.commit()
        session.refresh(settings)
    return settings


def _ensure_username_column() -> None:
    """Add username column to legacy SQLite users table if migrating from an older DB."""
    if not IS_SQLITE:
        return
    with engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(users)").fetchall()
        }
        if cols and "username" not in cols:
            conn.exec_driver_sql("ALTER TABLE users ADD COLUMN username VARCHAR(80)")
            conn.exec_driver_sql(
                "UPDATE users SET username = LOWER(email) WHERE username IS NULL OR username = ''"
            )
            conn.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_username ON users (username)"
            )


def _ensure_fine_source_columns(target_engine: Engine = engine) -> None:
    """Add source book/copy links used by imported fine records."""
    with target_engine.begin() as conn:
        if target_engine.dialect.name == "sqlite":
            columns = {
                row[1]
                for row in conn.exec_driver_sql("PRAGMA table_info(fines)").fetchall()
            }
        else:
            from sqlalchemy import inspect

            columns = {column["name"] for column in inspect(conn).get_columns("fines")}

        if not columns:
            return
        if "book_id" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE fines ADD COLUMN book_id INTEGER REFERENCES books(id)"
            )
        if "copy_id" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE fines ADD COLUMN copy_id INTEGER REFERENCES book_copies(id)"
            )


def init_db() -> None:
    """Create all tables (if missing), migrate legacy username column, and remove default accounts."""
    # Ensure models are imported before metadata.create_all
    from ptut_library import models as _models  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _ensure_username_column()
    _ensure_fine_source_columns(engine)
    with get_session() as session:
        ensure_default_settings(session)
        session.exec(select(LibrarySettings).where(LibrarySettings.id == 1)).first()

