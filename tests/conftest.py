"""Shared fixtures: every test gets its own empty in-memory database."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel

from ptut_library.models import Book, BookCopy, Student, User
from ptut_library.services.auth_service import register_admin

BOOK_PRICE = Decimal("1000.00")


@dataclass(frozen=True)
class Library:
    """A tiny library: one admin, two students, and one book with four copies."""

    session: Session
    admin: User
    student: Student
    other_student: Student
    book: Book
    copies: tuple[BookCopy, ...]


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        yield db
    engine.dispose()


def _student(roll: str, name: str) -> Student:
    return Student(
        roll_number=roll,
        full_name=name,
        faculty="Faculty of Business and Information Technology",
        department="Software Engineering Technology",
        semester=5,
        section="A",
    )


@pytest.fixture
def library(session: Session) -> Library:
    admin = register_admin(
        session,
        full_name="Test Admin",
        username="testadmin",
        password="testpass123",
        confirm_password="testpass123",
    )
    student = _student("PTUT-TEST-001", "First Student")
    other = _student("PTUT-TEST-002", "Second Student")
    book = Book(
        title="Test Book",
        author="Test Author",
        isbn="9780000000001",
        category="Software Engineering",
        publisher="Test Press",
        edition="1st",
        price=BOOK_PRICE,
        shelf_location="Block A",
    )
    session.add_all([student, other, book])
    session.flush()
    copies = tuple(BookCopy(book_id=book.id, accession_no=f"ACC-{n}") for n in range(1, 5))
    session.add_all(copies)
    session.commit()
    return Library(session, admin, student, other, book, copies)
