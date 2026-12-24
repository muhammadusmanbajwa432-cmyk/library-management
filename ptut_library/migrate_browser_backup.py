"""Import a React browser backup and legacy auth accounts into the Reflex database."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum
from pathlib import Path
from typing import Any, TypeVar

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, func
from sqlmodel import Session, SQLModel, select

from ptut_library.database import engine as app_engine, init_db
from ptut_library.models import (
    ActivityAction,
    ActivityLog,
    Book,
    BookCondition,
    BookCopy,
    CopyStatus,
    Fine,
    FineStatus,
    FineType,
    LibrarySettings,
    Loan,
    LoanStatus,
    LossRecord,
    LossStatus,
    Student,
    User,
    UserRole,
)

EnumValue = TypeVar("EnumValue", bound=Enum)


def _record(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object.")
    return value


def _records(data: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = data.get(key)
    if not isinstance(value, list):
        raise ValueError(f"Backup data.{key} must be a JSON array.")
    return [_record(item, f"data.{key}[{index}]") for index, item in enumerate(value)]


def _text(record: dict[str, Any], key: str, label: str) -> str:
    value = record.get(key)
    if not isinstance(value, str):
        raise ValueError(f"{label}.{key} must be a string.")
    return value


def _optional_text(record: dict[str, Any], key: str) -> str | None:
    value = record.get(key)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string or null.")
    return value


def _boolean(record: dict[str, Any], key: str, default: bool = False) -> bool:
    value = record.get(key, default)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be a boolean.")
    return value


def _integer(record: dict[str, Any], key: str, optional: bool = False) -> int | None:
    value = record.get(key)
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{key} must be an integer.")
    return value


def _required_integer(record: dict[str, Any], key: str) -> int:
    value = _integer(record, key)
    if value is None:
        raise ValueError(f"{key} is required.")
    return value


def _decimal(record: dict[str, Any], key: str) -> Decimal:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f"{key} must be a number.")
    try:
        parsed = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{key} must be a valid decimal number.") from exc
    if not parsed.is_finite():
        raise ValueError(f"{key} must be a finite decimal number.")
    return parsed


def _datetime(record: dict[str, Any], key: str, optional: bool = False) -> datetime | None:
    value = record.get(key)
    if value is None or value == "":
        if optional:
            return None
        raise ValueError(f"{key} is required.")
    if not isinstance(value, str):
        raise ValueError(f"{key} must be an ISO-8601 datetime.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{key} must be an ISO-8601 datetime.") from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _required_datetime(record: dict[str, Any], key: str) -> datetime:
    value = _datetime(record, key)
    if value is None:
        raise ValueError(f"{key} is required.")
    return value


def _date(record: dict[str, Any], key: str) -> date:
    value = _text(record, key, key)
    try:
        return date.fromisoformat(value[:10])
    except ValueError as exc:
        raise ValueError(f"{key} must be an ISO-8601 date.") from exc


def _enum(enum_type: type[EnumValue], value: str, label: str) -> EnumValue:
    try:
        return enum_type(value)
    except ValueError as exc:
        raise ValueError(f"{label} has unsupported value {value!r}.") from exc


def _source_id(record: dict[str, Any], key: str = "id") -> str:
    value = record.get(key)
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        raise ValueError(f"{key} must be a string or integer identifier.")
    return str(value)


def _mapped_id(value: Any, mapping: dict[str, int], label: str) -> int | None:
    if value is None or value == "":
        return None
    if not isinstance(value, (str, int)) or isinstance(value, bool):
        raise ValueError(f"{label} must be a string or integer identifier.")
    source_id = str(value)
    if source_id not in mapping:
        raise ValueError(f"{label} refers to missing source id {source_id!r}.")
    return mapping[source_id]


def _required_mapped_id(value: Any, mapping: dict[str, int], label: str) -> int:
    mapped = _mapped_id(value, mapping, label)
    if mapped is None:
        raise ValueError(f"{label} is required.")
    return mapped


def _legacy_password_hash(account: dict[str, Any]) -> str:
    salt = account.get("password_salt", account.get("passwordSalt"))
    password_hash = account.get("password_hash", account.get("passwordHash"))
    if not isinstance(salt, str) or not isinstance(password_hash, str):
        raise ValueError("A legacy admin record is missing its password hash fields.")
    try:
        salt_bytes = bytes.fromhex(salt)
        hash_bytes = bytes.fromhex(password_hash)
    except ValueError as exc:
        raise ValueError("A legacy admin record has an invalid scrypt hash.") from exc
    if len(salt_bytes) != 16 or len(hash_bytes) != 64:
        raise ValueError("A legacy admin record has an invalid scrypt hash length.")
    return f"scrypt${salt}${password_hash}"


def _add_user(
    session: Session,
    *,
    username: str,
    full_name: str,
    role: UserRole,
    password_hash: str = "",
    is_active: bool = False,
    email: str | None = None,
) -> User:
    cleaned_username = username.strip().lower()
    existing = session.exec(
        select(User).where(func.lower(User.username) == cleaned_username)
    ).first()
    if existing is not None:
        return existing
    user = User(
        username=cleaned_username,
        email=email,
        full_name=full_name.strip()[:150] or cleaned_username,
        password_hash=password_hash,
        role=role,
        is_active=is_active,
    )
    session.add(user)
    session.flush()
    return user


def _legacy_actor(
    session: Session,
    name: str | None,
    actor_cache: dict[str, int],
) -> int | None:
    cleaned = (name or "").strip()
    if not cleaned:
        return None
    key = cleaned.casefold()
    if key in actor_cache:
        return actor_cache[key]
    username = "legacy-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:20]
    actor = _add_user(
        session,
        username=username,
        full_name=cleaned,
        role=UserRole.ADMIN,
    )
    actor_cache[key] = actor.id or 0
    return actor.id


def import_browser_backup(
    payload: dict[str, Any],
    target_engine: Engine,
    admin_accounts: list[dict[str, Any]] | None = None,
) -> dict[str, int]:
    """Import a versioned browser backup once; abort rather than merge library records."""
    if payload.get("format") != "ptut-library-browser-backup" or payload.get("version") != 1:
        raise ValueError("Unsupported backup format or version.")
    data = _record(payload.get("data"), "data")
    source_users = _records(data, "users")
    source_students = _records(data, "students")
    source_books = _records(data, "books")
    source_copies = _records(data, "copies")
    source_loans = _records(data, "loans")
    source_losses = _records(data, "lossRecords")
    source_fines = _records(data, "fines")
    source_activity = _records(data, "activityLogs")
    source_settings = _record(data.get("settings"), "data.settings")

    SQLModel.metadata.create_all(target_engine)
    counts = {
        "students": len(source_students),
        "books": len(source_books),
        "copies": len(source_copies),
        "loans": len(source_loans),
        "lossRecords": len(source_losses),
        "fines": len(source_fines),
        "activityLogs": len(source_activity),
        "adminAccounts": len(admin_accounts or []),
    }

    with Session(target_engine, expire_on_commit=False) as session:
        with session.begin():
            populated = any(
                session.exec(select(func.count()).select_from(model)).one()
                for model in (
                    Student,
                    Book,
                    BookCopy,
                    Loan,
                    LossRecord,
                    Fine,
                    ActivityLog,
                )
            )
            if populated:
                raise ValueError(
                    "The target database already contains library records; backup import was not applied."
                )

            user_ids: dict[str, int] = {}
            actor_cache: dict[str, int] = {}
            imported_admin_hashes: dict[str, str] = {}
            for account in admin_accounts or []:
                username = _text(account, "username", "admin account").strip().lower()
                if not username:
                    raise ValueError("A legacy admin account has an empty username.")
                full_name = account.get("full_name", account.get("fullName"))
                if not isinstance(full_name, str) or not full_name.strip():
                    raise ValueError(f"Legacy admin {username!r} has no full name.")
                encoded_hash = _legacy_password_hash(account)
                previous_hash = imported_admin_hashes.get(username)
                if previous_hash is not None and previous_hash != encoded_hash:
                    raise ValueError(
                        f"Legacy admin sources contain conflicting passwords for {username!r}."
                    )
                existing_user = session.exec(
                    select(User).where(func.lower(User.username) == username)
                ).first()
                if (
                    existing_user is not None
                    and existing_user.password_hash != encoded_hash
                ):
                    raise ValueError(
                        f"Target account {username!r} already has a different password; "
                        "account migration was not applied."
                    )
                user = _add_user(
                    session,
                    username=username,
                    full_name=full_name,
                    role=UserRole.ADMIN,
                    password_hash=encoded_hash,
                    is_active=True,
                )
                imported_admin_hashes[username] = encoded_hash
                if account.get("id") is not None:
                    user_ids[str(account["id"])] = user.id or 0
                actor_cache[full_name.casefold()] = user.id or 0
                actor_cache[username.casefold()] = user.id or 0

            source_user_students: dict[str, str] = {}
            for record in source_users:
                source_user_id = _source_id(record)
                username = _optional_text(record, "username") or (
                    "legacy-" + hashlib.sha256(source_user_id.encode("utf-8")).hexdigest()[:20]
                )
                full_name = _optional_text(record, "fullName") or username
                role = _enum(UserRole, _optional_text(record, "role") or "admin", "user role")
                user = _add_user(
                    session,
                    username=username,
                    full_name=full_name,
                    role=role,
                    is_active=False,
                    email=_optional_text(record, "email"),
                )
                user_ids[source_user_id] = user.id or 0
                if record.get("studentId") is not None:
                    source_user_students[source_user_id] = str(record["studentId"])

            student_ids: dict[str, int] = {}
            for record in source_students:
                source_id = _source_id(record)
                student = Student(
                    roll_number=_text(record, "rollNumber", "student"),
                    full_name=_text(record, "fullName", "student"),
                    faculty=_text(record, "faculty", "student"),
                    department=_text(record, "department", "student"),
                    semester=_integer(record, "semester", optional=True),
                    section=_text(record, "section", "student"),
                    email=_optional_text(record, "email") or "",
                    phone=_optional_text(record, "phone") or "",
                    is_archived=_boolean(record, "isArchived"),
                    created_at=_required_datetime(record, "createdAt"),
                    updated_at=_required_datetime(record, "updatedAt"),
                )
                session.add(student)
                session.flush()
                student_ids[source_id] = student.id or 0

            for source_user_id, source_student_id in source_user_students.items():
                student_id = student_ids.get(source_student_id)
                user_id = user_ids.get(source_user_id)
                if student_id is not None and user_id is not None:
                    student = session.get(Student, student_id)
                    if student is not None:
                        student.user_id = user_id

            book_ids: dict[str, int] = {}
            for record in source_books:
                source_id = _source_id(record)
                book = Book(
                    title=_text(record, "title", "book"),
                    author=_text(record, "author", "book"),
                    isbn=_text(record, "isbn", "book"),
                    category=_text(record, "category", "book"),
                    publisher=_text(record, "publisher", "book"),
                    edition=_text(record, "edition", "book"),
                    price=_decimal(record, "price"),
                    shelf_location=_text(record, "shelfLocation", "book"),
                    description=_optional_text(record, "description"),
                    is_archived=_boolean(record, "isArchived"),
                    archived_at=_datetime(record, "archivedAt", optional=True),
                    created_at=_required_datetime(record, "createdAt"),
                )
                session.add(book)
                session.flush()
                book_ids[source_id] = book.id or 0

            copy_ids: dict[str, int] = {}
            for record in source_copies:
                source_id = _source_id(record)
                copy = BookCopy(
                    book_id=_required_mapped_id(
                        record.get("bookId"), book_ids, "copy.bookId"
                    ),
                    accession_no=_text(record, "accessionNo", "copy"),
                    status=_enum(CopyStatus, _text(record, "status", "copy"), "copy status"),
                    condition=_enum(
                        BookCondition,
                        _text(record, "condition", "copy"),
                        "copy condition",
                    ),
                    shelf_override=_optional_text(record, "shelfOverride"),
                    acquired_at=_date(record, "acquiredAt"),
                    notes=_optional_text(record, "notes"),
                    created_at=datetime.now(timezone.utc),
                )
                session.add(copy)
                session.flush()
                copy_ids[source_id] = copy.id or 0

            loan_ids: dict[str, int] = {}
            for record in source_loans:
                source_id = _source_id(record)
                issuer_id = _mapped_id(
                    record.get("issuedByUserId"), user_ids, "loan.issuedByUserId"
                )
                if issuer_id is None:
                    issuer_id = _legacy_actor(
                        session, _optional_text(record, "issuedByName"), actor_cache
                    )
                returned_to_id = _mapped_id(
                    record.get("returnedToUserId"), user_ids, "loan.returnedToUserId"
                )
                if returned_to_id is None:
                    returned_to_id = _legacy_actor(
                        session, _optional_text(record, "returnedToName"), actor_cache
                    )
                loan = Loan(
                    copy_id=_required_mapped_id(
                        record.get("copyId"), copy_ids, "loan.copyId"
                    ),
                    student_id=_required_mapped_id(
                        record.get("studentId"), student_ids, "loan.studentId"
                    ),
                    issued_by_user_id=issuer_id,
                    returned_to_user_id=returned_to_id,
                    issued_at=_required_datetime(record, "issuedAt"),
                    due_date=_required_datetime(record, "dueDate"),
                    returned_at=_datetime(record, "returnedAt", optional=True),
                    status=_enum(LoanStatus, _text(record, "status", "loan"), "loan status"),
                    return_condition=(
                        _enum(BookCondition, record["returnCondition"], "return condition")
                        if record.get("returnCondition")
                        else None
                    ),
                    notes=_optional_text(record, "notes"),
                )
                session.add(loan)
                session.flush()
                loan_ids[source_id] = loan.id or 0

            loss_ids: dict[str, int] = {}
            for record in source_losses:
                source_id = _source_id(record)
                reported_by = _legacy_actor(
                    session, _optional_text(record, "reportedByName"), actor_cache
                )
                recovered_by = _legacy_actor(
                    session, _optional_text(record, "recoveredByName"), actor_cache
                )
                loss = LossRecord(
                    copy_id=_required_mapped_id(
                        record.get("copyId"), copy_ids, "loss.copyId"
                    ),
                    loan_id=_mapped_id(record.get("loanId"), loan_ids, "loss.loanId"),
                    student_id=_mapped_id(record.get("studentId"), student_ids, "loss.studentId"),
                    reported_by_user_id=reported_by,
                    reported_at=_required_datetime(record, "reportedAt"),
                    reason=_text(record, "reason", "loss record"),
                    status=_enum(
                        LossStatus,
                        _text(record, "status", "loss record"),
                        "loss status",
                    ),
                    recovered_at=_datetime(record, "recoveredAt", optional=True),
                    recovered_by_user_id=recovered_by,
                    recovered_condition=(
                        _enum(BookCondition, record["recoveredCondition"], "recovered condition")
                        if record.get("recoveredCondition")
                        else None
                    ),
                    recovery_notes=_optional_text(record, "recoveryNotes"),
                )
                session.add(loss)
                session.flush()
                loss_ids[source_id] = loss.id or 0

            for record in source_fines:
                handled_by = _legacy_actor(
                    session, _optional_text(record, "handledByName"), actor_cache
                )
                fine = Fine(
                    receipt_no=_text(record, "receiptNo", "fine"),
                    student_id=_required_mapped_id(
                        record.get("studentId"), student_ids, "fine.studentId"
                    ),
                    loan_id=_mapped_id(record.get("loanId"), loan_ids, "fine.loanId"),
                    loss_record_id=_mapped_id(
                        record.get("lossRecordId"), loss_ids, "fine.lossRecordId"
                    ),
                    book_id=_mapped_id(record.get("bookId"), book_ids, "fine.bookId"),
                    copy_id=_mapped_id(record.get("copyId"), copy_ids, "fine.copyId"),
                    fine_type=_enum(FineType, _text(record, "fineType", "fine"), "fine type"),
                    amount=_decimal(record, "amount"),
                    calculation_detail=_text(record, "calculationDetail", "fine"),
                    status=_enum(FineStatus, _text(record, "status", "fine"), "fine status"),
                    issued_at=_required_datetime(record, "issuedAt"),
                    paid_at=_datetime(record, "paidAt", optional=True),
                    waived_at=_datetime(record, "waivedAt", optional=True),
                    waive_reason=_optional_text(record, "waiveReason"),
                    handled_by_user_id=handled_by,
                )
                session.add(fine)

            for record in source_activity:
                actor_id = _mapped_id(
                    record.get("actorUserId"), user_ids, "activity.actorUserId"
                )
                if actor_id is None:
                    actor_id = _legacy_actor(
                        session, _optional_text(record, "actorName"), actor_cache
                    )
                session.add(
                    ActivityLog(
                        action=_enum(
                            ActivityAction,
                            _text(record, "action", "activity log"),
                            "activity action",
                        ),
                        actor_user_id=actor_id,
                        student_id=_mapped_id(
                            record.get("studentId"), student_ids, "activity.studentId"
                        ),
                        book_id=_mapped_id(
                            record.get("bookId"), book_ids, "activity.bookId"
                        ),
                        copy_id=_mapped_id(
                            record.get("copyId"), copy_ids, "activity.copyId"
                        ),
                        department=_optional_text(record, "department"),
                        section=_optional_text(record, "section"),
                        summary=_text(record, "summary", "activity log"),
                        created_at=_required_datetime(record, "createdAt"),
                    )
                )

            settings = session.get(LibrarySettings, 1) or LibrarySettings(id=1)
            settings.loan_period_days = _required_integer(
                source_settings, "loanPeriodDays"
            )
            settings.max_books_per_student = _required_integer(
                source_settings, "maxBooksPerStudent"
            )
            settings.late_fine_per_day = _decimal(source_settings, "lateFinePerDay")
            settings.damage_fine_pct_damaged = _decimal(
                source_settings, "damageFinePctDamaged"
            )
            settings.damage_fine_pct_torn = _decimal(source_settings, "damageFinePctTorn")
            settings.lost_processing_charge = _decimal(
                source_settings, "lostProcessingCharge"
            )
            settings.block_on_overdue = _boolean(source_settings, "blockOnOverdue")
            settings.block_on_unpaid_fines = _boolean(source_settings, "blockOnUnpaidFines")
            settings.updated_at = _required_datetime(source_settings, "updatedAt")
            settings.updated_by_user_id = _legacy_actor(
                session, _optional_text(source_settings, "updatedByName"), actor_cache
            )
            session.add(settings)

    return counts


def _load_admin_file(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to read legacy admin file {path}.") from exc
    if not isinstance(records, list):
        raise ValueError("Legacy admin file must contain a JSON array.")
    return [_record(item, "legacy admin") for item in records]


def _load_neon_admins(connection_string: str) -> list[dict[str, Any]]:
    source_engine = create_engine(connection_string, pool_pre_ping=True)
    try:
        with source_engine.connect() as connection:
            rows = connection.exec_driver_sql(
                """
                SELECT id, full_name, username, password_salt, password_hash
                FROM library_admin_accounts
                ORDER BY created_at
                """
            ).mappings()
            return [dict(row) for row in rows]
    finally:
        source_engine.dispose()


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path, help="Downloaded PTUT browser backup JSON")
    parser.add_argument(
        "--admins-file",
        type=Path,
        default=Path(".ptut_data/admins.json"),
        help="Optional local legacy admin file (default: .ptut_data/admins.json)",
    )
    args = parser.parse_args()
    try:
        payload = _record(
            json.loads(args.backup.read_text(encoding="utf-8")),
            "backup",
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Unable to read browser backup: {exc}") from exc

    admin_accounts = _load_admin_file(args.admins_file)
    neon_url = os.getenv("LEGACY_AUTH_DATABASE_URL", "").strip()
    if neon_url:
        admin_accounts.extend(_load_neon_admins(neon_url))
    init_db()
    counts = import_browser_backup(payload, app_engine, admin_accounts)
    print("Imported PTUT library backup:")
    for name, count in counts.items():
        print(f"  {name}: {count}")
    print("Admin sessions were not copied; imported accounts must sign in again.")


if __name__ == "__main__":
    main()
