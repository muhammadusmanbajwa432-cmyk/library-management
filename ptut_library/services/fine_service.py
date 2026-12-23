"""Automated fine calculation, receipt numbering, payment, and waiver service."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from sqlmodel import Session, func, select

from ptut_library.models import (
    ActivityAction,
    Book,
    BookCondition,
    Fine,
    FineStatus,
    FineType,
    LibrarySettings,
    Student,
)
from ptut_library.services.audit_service import log_activity


def _q2(value: Decimal) -> Decimal:
    """Round a Decimal to 2 decimal places for PKR currency."""
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def generate_receipt_no(session: Session) -> str:
    """Generate sequential human-readable receipt number RCPT-YYYY-XXXX."""
    year = datetime.now(timezone.utc).year
    count = session.exec(select(func.count(Fine.id))).one() or 0
    candidate_num = int(count) + 1
    while True:
        receipt_no = f"RCPT-{year}-{candidate_num:04d}"
        exists = session.exec(select(Fine.id).where(Fine.receipt_no == receipt_no)).first()
        if exists is None:
            return receipt_no
        candidate_num += 1


def as_utc(dt: datetime) -> datetime:
    """Convert naive SQLite datetime to UTC-aware datetime."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calculate_late_fine(
    due_date: datetime,
    returned_at: datetime,
    settings: LibrarySettings,
) -> tuple[int, Decimal, str]:
    """Return (late_days, amount, formula_detail) for a return timestamp."""
    due = as_utc(due_date).date()
    ret = as_utc(returned_at).date()
    late_days = max(0, (ret - due).days)
    if late_days <= 0:
        return 0, Decimal("0.00"), "Returned on time"
    rate = _q2(Decimal(settings.late_fine_per_day))
    amount = _q2(rate * Decimal(late_days))
    detail = f"{late_days} late day(s) x Rs. {rate:.2f}/day"
    return late_days, amount, detail


def calculate_damage_fine(
    book_price: Decimal,
    condition: BookCondition,
    settings: LibrarySettings,
) -> tuple[Decimal, str]:
    """Return (amount, formula_detail) based on damage severity percentage."""
    price = _q2(Decimal(book_price))
    if condition == BookCondition.GOOD:
        return Decimal("0.00"), "No damage"
    if condition == BookCondition.DAMAGED:
        pct = _q2(Decimal(settings.damage_fine_pct_damaged))
        amount = _q2(price * pct / Decimal("100"))
        return amount, f"Damaged ({pct:.0f}% of Rs. {price:.2f})"
    pct = _q2(Decimal(settings.damage_fine_pct_torn))
    amount = _q2(price * pct / Decimal("100"))
    return amount, f"Torn ({pct:.0f}% of Rs. {price:.2f})"


def calculate_lost_fine(
    book_price: Decimal,
    settings: LibrarySettings,
) -> tuple[Decimal, str]:
    """Return (amount, formula_detail) for book price + processing charge."""
    price = _q2(Decimal(book_price))
    proc = _q2(Decimal(settings.lost_processing_charge))
    total = _q2(price + proc)
    return total, f"Book price Rs. {price:.2f} + processing Rs. {proc:.2f}"


def get_student_unpaid_total(session: Session, student_id: int) -> Decimal:
    """Return total unpaid fines in Rs. for a student."""
    result = session.exec(
        select(func.coalesce(func.sum(Fine.amount), 0)).where(
            Fine.student_id == student_id,
            Fine.status == FineStatus.UNPAID,
        )
    ).one()
    return _q2(Decimal(str(result or 0)))


def create_fine_record(
    session: Session,
    *,
    student: Student,
    fine_type: FineType,
    amount: Decimal,
    calculation_detail: str,
    actor_user_id: int,
    loan_id: Optional[int] = None,
    loss_record_id: Optional[int] = None,
    book: Optional[Book] = None,
) -> Fine:
    """Create a new unpaid Fine record and append an audit log entry."""
    fine = Fine(
        receipt_no=generate_receipt_no(session),
        student_id=student.id or 0,
        loan_id=loan_id,
        loss_record_id=loss_record_id,
        fine_type=fine_type,
        amount=_q2(amount),
        calculation_detail=calculation_detail,
        status=FineStatus.UNPAID,
        issued_at=datetime.now(timezone.utc),
    )
    session.add(fine)
    session.flush()
    log_activity(
        session,
        action=ActivityAction.FINE_CREATED,
        actor_user_id=actor_user_id,
        student=student,
        book=book,
        summary=(
            f"Fine {fine.receipt_no} ({fine_type.value}) of Rs. {fine.amount:.2f} "
            f"applied to {student.full_name} ({student.roll_number}) — {calculation_detail}."
        ),
    )
    return fine


def mark_fine_paid(session: Session, fine_id: int, actor_user_id: int) -> Fine:
    """Mark an unpaid fine as paid and record payment timestamp + audit log."""
    fine = session.get(Fine, fine_id)
    if fine is None:
        raise ValueError("Fine record not found.")
    if fine.status != FineStatus.UNPAID:
        raise ValueError(f"Only unpaid fines can be collected (current status: {fine.status.value}).")

    student = session.get(Student, fine.student_id)
    fine.status = FineStatus.PAID
    fine.paid_at = datetime.now(timezone.utc)
    fine.handled_by_user_id = actor_user_id
    session.add(fine)
    log_activity(
        session,
        action=ActivityAction.FINE_PAID,
        actor_user_id=actor_user_id,
        student=student,
        summary=(
            f"Collected Rs. {Decimal(fine.amount):.2f} for receipt {fine.receipt_no} "
            f"({fine.fine_type.value})."
        ),
    )
    session.commit()
    session.refresh(fine)
    return fine


def waive_fine(session: Session, fine_id: int, reason: str, actor_user_id: int) -> Fine:
    """Waive an unpaid fine with a mandatory administrative reason."""
    cleaned_reason = reason.strip()
    if not cleaned_reason:
        raise ValueError("Please provide a reason for waiving this fine.")

    fine = session.get(Fine, fine_id)
    if fine is None:
        raise ValueError("Fine record not found.")
    if fine.status != FineStatus.UNPAID:
        raise ValueError(f"Only unpaid fines can be waived (current status: {fine.status.value}).")

    student = session.get(Student, fine.student_id)
    fine.status = FineStatus.WAIVED
    fine.waived_at = datetime.now(timezone.utc)
    fine.waive_reason = cleaned_reason
    fine.handled_by_user_id = actor_user_id
    session.add(fine)
    log_activity(
        session,
        action=ActivityAction.FINE_WAIVED,
        actor_user_id=actor_user_id,
        student=student,
        summary=(
            f"Waived Rs. {Decimal(fine.amount):.2f} for receipt {fine.receipt_no}. "
            f"Reason: {cleaned_reason}"
        ),
    )
    session.commit()
    session.refresh(fine)
    return fine
