"""SQLModel relational schema for PTUT Library Management System.

Designed to run on SQLite locally and migrate directly to PostgreSQL
(including Supabase) by changing DATABASE_URL only.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import CheckConstraint, Column, DateTime, Numeric, String, Text
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class UserRole(str, Enum):
    ADMIN = "admin"
    STUDENT = "student"


class CopyStatus(str, Enum):
    AVAILABLE = "available"
    ISSUED = "issued"
    LOST = "lost"
    DAMAGED = "damaged"
    ARCHIVED = "archived"


class BookCondition(str, Enum):
    GOOD = "good"
    DAMAGED = "damaged"
    TORN = "torn"


class LoanStatus(str, Enum):
    ISSUED = "issued"
    RETURNED = "returned"
    OVERDUE = "overdue"
    LOST = "lost"


class LossStatus(str, Enum):
    LOST = "lost"
    RECOVERED = "recovered"


class FineType(str, Enum):
    LATE = "late"
    DAMAGE = "damage"
    LOST = "lost"


class FineStatus(str, Enum):
    UNPAID = "unpaid"
    PAID = "paid"
    WAIVED = "waived"


class ActivityAction(str, Enum):
    BOOK_ADDED = "book_added"
    BOOK_UPDATED = "book_updated"
    BOOK_ARCHIVED = "book_archived"
    COPY_ADDED = "copy_added"
    COPY_UPDATED = "copy_updated"
    BOOK_ISSUED = "book_issued"
    BOOK_RETURNED = "book_returned"
    BOOK_DAMAGED = "book_damaged"
    BOOK_LOST = "book_lost"
    BOOK_RECOVERED = "book_recovered"
    FINE_CREATED = "fine_created"
    FINE_PAID = "fine_paid"
    FINE_WAIVED = "fine_waived"
    STUDENT_ADDED = "student_added"
    STUDENT_UPDATED = "student_updated"
    STUDENT_ARCHIVED = "student_archived"
    SETTINGS_UPDATED = "settings_updated"


class User(SQLModel, table=True):
    """Authentication account for library admins (unique username + bcrypt hash)."""

    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(sa_column=Column(String(80), unique=True, index=True, nullable=False))
    email: Optional[str] = Field(default=None, sa_column=Column(String(180), unique=True, index=True, nullable=True))
    full_name: str = Field(max_length=150)
    password_hash: str = Field(sa_column=Column(String(255), nullable=False))
    role: UserRole = Field(default=UserRole.ADMIN, index=True)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class AuthSession(SQLModel, table=True):
    """Server-side opaque session tokens hashed with SHA-256."""

    __tablename__ = "auth_sessions"

    id: Optional[int] = Field(default=None, primary_key=True)
    token_hash: str = Field(sa_column=Column(String(128), unique=True, index=True, nullable=False))
    user_id: int = Field(foreign_key="users.id", index=True)
    expires_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class Student(SQLModel, table=True):
    """PTUT student profile linked optionally to a User login."""

    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "semester IS NULL OR (semester >= 1 AND semester <= 8)",
            name="ck_student_semester_range",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id", unique=True, index=True)
    roll_number: str = Field(sa_column=Column(String(64), unique=True, index=True, nullable=False))
    full_name: str = Field(max_length=150, index=True)
    faculty: str = Field(max_length=160)
    department: str = Field(max_length=160, index=True)
    semester: Optional[int] = Field(default=None)
    section: str = Field(max_length=16, index=True)
    email: str = Field(default="", max_length=180, index=True)
    phone: str = Field(default="", max_length=40)
    is_archived: bool = Field(default=False, index=True)
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class Book(SQLModel, table=True):
    """Bibliographic title record; physical copies live in book_copies."""

    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_book_price_non_negative"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(max_length=255, index=True)
    author: str = Field(max_length=200, index=True)
    isbn: str = Field(sa_column=Column(String(40), unique=True, index=True, nullable=False))
    category: str = Field(max_length=100, index=True)
    publisher: str = Field(max_length=160)
    edition: str = Field(max_length=80)
    price: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    shelf_location: str = Field(max_length=120)
    description: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    is_archived: bool = Field(default=False, index=True)
    archived_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class BookCopy(SQLModel, table=True):
    """Individual physical copy tracked by unique accession number."""

    __tablename__ = "book_copies"

    id: Optional[int] = Field(default=None, primary_key=True)
    book_id: int = Field(foreign_key="books.id", index=True)
    accession_no: str = Field(sa_column=Column(String(64), unique=True, index=True, nullable=False))
    status: CopyStatus = Field(default=CopyStatus.AVAILABLE, index=True)
    condition: BookCondition = Field(default=BookCondition.GOOD)
    shelf_override: Optional[str] = Field(default=None, max_length=120)
    acquired_at: date = Field(default_factory=date.today)
    notes: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )


class Loan(SQLModel, table=True):
    """Immutable issue/return transaction history (never hard-deleted)."""

    __tablename__ = "loans"

    id: Optional[int] = Field(default=None, primary_key=True)
    copy_id: int = Field(foreign_key="book_copies.id", index=True)
    student_id: int = Field(foreign_key="students.id", index=True)
    issued_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    returned_to_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    issued_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )
    due_date: datetime = Field(
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )
    returned_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    status: LoanStatus = Field(default=LoanStatus.ISSUED, index=True)
    return_condition: Optional[BookCondition] = Field(default=None)
    notes: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))


class LossRecord(SQLModel, table=True):
    """Tracks lost/misplaced physical copies and later recovery."""

    __tablename__ = "loss_records"

    id: Optional[int] = Field(default=None, primary_key=True)
    copy_id: int = Field(foreign_key="book_copies.id", index=True)
    loan_id: Optional[int] = Field(default=None, foreign_key="loans.id", index=True)
    student_id: Optional[int] = Field(default=None, foreign_key="students.id", index=True)
    reported_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    reported_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )
    reason: str = Field(sa_column=Column(Text, nullable=False))
    status: LossStatus = Field(default=LossStatus.LOST, index=True)
    recovered_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    recovered_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    recovered_condition: Optional[BookCondition] = Field(default=None)
    recovery_notes: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))


class Fine(SQLModel, table=True):
    """Fine ledger for late returns, damage, and lost book replacements."""

    __tablename__ = "fines"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_fine_amount_non_negative"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    receipt_no: str = Field(sa_column=Column(String(64), unique=True, index=True, nullable=False))
    student_id: int = Field(foreign_key="students.id", index=True)
    loan_id: Optional[int] = Field(default=None, foreign_key="loans.id", index=True)
    loss_record_id: Optional[int] = Field(default=None, foreign_key="loss_records.id", index=True)
    book_id: Optional[int] = Field(default=None, foreign_key="books.id", index=True)
    copy_id: Optional[int] = Field(default=None, foreign_key="book_copies.id", index=True)
    fine_type: FineType = Field(index=True)
    amount: Decimal = Field(sa_column=Column(Numeric(10, 2), nullable=False))
    calculation_detail: str = Field(sa_column=Column(Text, nullable=False))
    status: FineStatus = Field(default=FineStatus.UNPAID, index=True)
    issued_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )
    paid_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    waived_at: Optional[datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    waive_reason: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    handled_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")


class ActivityLog(SQLModel, table=True):
    """Append-only audit trail across all library operations."""

    __tablename__ = "activity_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    action: ActivityAction = Field(index=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    student_id: Optional[int] = Field(default=None, foreign_key="students.id", index=True)
    book_id: Optional[int] = Field(default=None, foreign_key="books.id", index=True)
    copy_id: Optional[int] = Field(default=None, foreign_key="book_copies.id", index=True)
    department: Optional[str] = Field(default=None, max_length=160, index=True)
    section: Optional[str] = Field(default=None, max_length=16, index=True)
    summary: str = Field(sa_column=Column(Text, nullable=False))
    created_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False, index=True),
    )


class LibrarySettings(SQLModel, table=True):
    """Singleton table storing editable business rules (id always equals 1)."""

    __tablename__ = "library_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_library_settings_singleton"),
        CheckConstraint("loan_period_days >= 1", name="ck_loan_period_positive"),
        CheckConstraint("max_books_per_student >= 1", name="ck_max_books_positive"),
    )

    id: int = Field(default=1, primary_key=True)
    loan_period_days: int = Field(default=14)
    max_books_per_student: int = Field(default=3)
    late_fine_per_day: Decimal = Field(
        default=Decimal("10.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    damage_fine_pct_damaged: Decimal = Field(
        default=Decimal("25.00"),
        sa_column=Column(Numeric(5, 2), nullable=False),
    )
    damage_fine_pct_torn: Decimal = Field(
        default=Decimal("50.00"),
        sa_column=Column(Numeric(5, 2), nullable=False),
    )
    lost_processing_charge: Decimal = Field(
        default=Decimal("500.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    block_on_overdue: bool = Field(default=True)
    block_on_unpaid_fines: bool = Field(default=True)
    updated_at: datetime = Field(
        default_factory=utc_now,
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )
    updated_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
