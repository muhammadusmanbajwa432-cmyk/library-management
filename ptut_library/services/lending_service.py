"""Transactional lending engine: eligibility, issue, return, lost & recovery."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlmodel import Session, select

from ptut_library.database import ensure_default_settings
from ptut_library.models import (
    ActivityAction,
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
)
from ptut_library.services.audit_service import log_activity
from ptut_library.services.fine_service import (
    as_utc,
    calculate_damage_fine,
    calculate_late_fine,
    calculate_lost_fine,
    create_fine_record,
    get_student_unpaid_total,
)


@dataclass
class EligibilityResult:
    eligible: bool
    active_count: int
    max_allowed: int
    overdue_count: int
    unpaid_total: Decimal
    reasons: list[str]


def refresh_overdue_statuses(session: Session) -> int:
    """Promote issued loans past their due date to overdue."""
    now = datetime.now(timezone.utc)
    active_loans = session.exec(select(Loan).where(Loan.status == LoanStatus.ISSUED)).all()
    updated = 0
    for loan in active_loans:
        if as_utc(loan.due_date) < now:
            loan.status = LoanStatus.OVERDUE
            session.add(loan)
            updated += 1
    if updated:
        session.commit()
    return updated


def check_student_eligibility(
    session: Session,
    student_id: int,
    settings: Optional[LibrarySettings] = None,
) -> EligibilityResult:
    """Evaluate all lending rules for a student before issuing a book."""
    refresh_overdue_statuses(session)
    cfg = settings or ensure_default_settings(session)
    student = session.get(Student, student_id)
    if student is None:
        return EligibilityResult(False, 0, cfg.max_books_per_student, 0, Decimal("0.00"), ["Student record not found."])

    reasons: list[str] = []
    if student.is_archived:
        reasons.append("Student account is archived.")

    active_loans = session.exec(
        select(Loan).where(
            Loan.student_id == student_id,
            Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE]),
        )
    ).all()
    active_count = len(active_loans)
    overdue_count = sum(1 for ln in active_loans if ln.status == LoanStatus.OVERDUE)
    unpaid_total = get_student_unpaid_total(session, student_id)

    if active_count >= cfg.max_books_per_student:
        reasons.append(
            f"Maximum borrowing limit reached ({active_count}/{cfg.max_books_per_student} active books)."
        )
    if cfg.block_on_overdue and overdue_count > 0:
        reasons.append(f"Student has {overdue_count} overdue book(s) that must be returned first.")
    if cfg.block_on_unpaid_fines and unpaid_total > Decimal("0.00"):
        reasons.append(f"Student has Rs. {unpaid_total:.2f} in unpaid fines.")

    return EligibilityResult(
        eligible=len(reasons) == 0,
        active_count=active_count,
        max_allowed=cfg.max_books_per_student,
        overdue_count=overdue_count,
        unpaid_total=unpaid_total,
        reasons=reasons,
    )


def issue_book(
    session: Session,
    *,
    student_id: int,
    copy_id: int,
    actor_user_id: int,
    notes: str = "",
) -> Loan:
    """Atomically validate lending rules and issue a physical copy to a student."""
    settings = ensure_default_settings(session)
    eligibility = check_student_eligibility(session, student_id, settings)
    if not eligibility.eligible:
        raise ValueError(" ".join(eligibility.reasons))

    student = session.get(Student, student_id)
    copy = session.get(BookCopy, copy_id)
    if student is None or copy is None:
        raise ValueError("Selected student or physical copy does not exist.")
    if copy.status != CopyStatus.AVAILABLE:
        raise ValueError(
            f"Copy {copy.accession_no} is not available (current status: {copy.status.value})."
        )

    book = session.get(Book, copy.book_id)
    if book is None or book.is_archived:
        raise ValueError("This book title is archived and cannot be issued.")

    now = datetime.now(timezone.utc)
    due = now + timedelta(days=settings.loan_period_days)

    loan = Loan(
        copy_id=copy.id or 0,
        student_id=student.id or 0,
        issued_by_user_id=actor_user_id,
        issued_at=now,
        due_date=due,
        status=LoanStatus.ISSUED,
        notes=notes.strip() or None,
    )
    copy.status = CopyStatus.ISSUED
    session.add(loan)
    session.add(copy)
    session.flush()

    log_activity(
        session,
        action=ActivityAction.BOOK_ISSUED,
        actor_user_id=actor_user_id,
        student=student,
        book=book,
        copy=copy,
        summary=(
            f"Issued '{book.title}' ({copy.accession_no}) to {student.full_name} "
            f"({student.roll_number}, {student.department} Sec {student.section}). "
            f"Due {due.strftime('%d %b %Y')}."
        ),
    )
    session.commit()
    session.refresh(loan)
    return loan


def preview_return_fines(
    session: Session,
    loan_id: int,
    condition: BookCondition,
) -> dict[str, object]:
    """Preview automated late + damage fines before committing a return."""
    loan = session.get(Loan, loan_id)
    if loan is None:
        raise ValueError("Loan record not found.")
    copy = session.get(BookCopy, loan.copy_id)
    book = session.get(Book, copy.book_id) if copy else None
    if copy is None or book is None:
        raise ValueError("Associated book copy not found.")

    settings = ensure_default_settings(session)
    now = datetime.now(timezone.utc)
    late_days, late_amount, late_detail = calculate_late_fine(loan.due_date, now, settings)
    damage_amount, damage_detail = calculate_damage_fine(Decimal(book.price), condition, settings)
    total = late_amount + damage_amount
    return {
        "late_days": late_days,
        "late_amount": f"{late_amount:.2f}",
        "late_detail": late_detail,
        "damage_amount": f"{damage_amount:.2f}",
        "damage_detail": damage_detail,
        "total_amount": f"{total:.2f}",
        "book_price": f"{Decimal(book.price):.2f}",
    }


def return_book(
    session: Session,
    *,
    loan_id: int,
    condition: BookCondition,
    actor_user_id: int,
    notes: str = "",
) -> tuple[Loan, list[Fine]]:
    """Close a loan, update copy condition/status, and generate any applicable fines."""
    loan = session.get(Loan, loan_id)
    if loan is None:
        raise ValueError("Loan record not found.")
    if loan.status not in (LoanStatus.ISSUED, LoanStatus.OVERDUE):
        raise ValueError(f"This loan cannot be returned (current status: {loan.status.value}).")

    student = session.get(Student, loan.student_id)
    copy = session.get(BookCopy, loan.copy_id)
    book = session.get(Book, copy.book_id) if copy else None
    if student is None or copy is None or book is None:
        raise ValueError("Linked student or book copy is missing.")

    settings = ensure_default_settings(session)
    now = datetime.now(timezone.utc)
    loan.returned_at = now
    loan.returned_to_user_id = actor_user_id
    loan.return_condition = condition
    loan.status = LoanStatus.RETURNED
    if notes.strip():
        loan.notes = f"{loan.notes + ' | ' if loan.notes else ''}{notes.strip()}"

    copy.condition = condition
    if condition == BookCondition.GOOD:
        copy.status = CopyStatus.AVAILABLE
    else:
        copy.status = CopyStatus.DAMAGED

    session.add(loan)
    session.add(copy)

    created_fines: list[Fine] = []
    late_days, late_amount, late_detail = calculate_late_fine(loan.due_date, now, settings)
    if late_days > 0 and late_amount > Decimal("0.00"):
        created_fines.append(
            create_fine_record(
                session,
                student=student,
                fine_type=FineType.LATE,
                amount=late_amount,
                calculation_detail=late_detail,
                actor_user_id=actor_user_id,
                loan_id=loan.id,
                book=book,
            )
        )

    damage_amount, damage_detail = calculate_damage_fine(Decimal(book.price), condition, settings)
    if damage_amount > Decimal("0.00"):
        created_fines.append(
            create_fine_record(
                session,
                student=student,
                fine_type=FineType.DAMAGE,
                amount=damage_amount,
                calculation_detail=damage_detail,
                actor_user_id=actor_user_id,
                loan_id=loan.id,
                book=book,
            )
        )

    action = (
        ActivityAction.BOOK_RETURNED
        if condition == BookCondition.GOOD
        else ActivityAction.BOOK_DAMAGED
    )
    log_activity(
        session,
        action=action,
        actor_user_id=actor_user_id,
        student=student,
        book=book,
        copy=copy,
        summary=(
            f"Returned '{book.title}' ({copy.accession_no}) from {student.full_name} "
            f"({student.roll_number}) in '{condition.value}' condition. "
            f"Generated {len(created_fines)} fine(s)."
        ),
    )
    session.commit()
    session.refresh(loan)
    return loan, created_fines


def mark_copy_lost(
    session: Session,
    *,
    copy_id: int,
    reason: str,
    actor_user_id: int,
) -> tuple[LossRecord, Optional[Fine]]:
    """Mark a copy as lost/misplaced and apply replacement + processing fine if on loan."""
    cleaned_reason = reason.strip()
    if not cleaned_reason:
        raise ValueError("Please describe why the book is being marked as lost.")

    copy = session.get(BookCopy, copy_id)
    if copy is None:
        raise ValueError("Physical copy not found.")
    if copy.status == CopyStatus.LOST:
        raise ValueError(f"Copy {copy.accession_no} is already marked as lost.")
    if copy.status == CopyStatus.ARCHIVED:
        raise ValueError("Archived copies cannot be marked as lost.")

    book = session.get(Book, copy.book_id)
    if book is None:
        raise ValueError("Parent book record not found.")

    active_loan = session.exec(
        select(Loan).where(
            Loan.copy_id == copy_id,
            Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE]),
        )
    ).first()
    student = session.get(Student, active_loan.student_id) if active_loan else None

    if active_loan:
        active_loan.status = LoanStatus.LOST
        session.add(active_loan)

    copy.status = CopyStatus.LOST
    session.add(copy)

    loss_record = LossRecord(
        copy_id=copy.id or 0,
        loan_id=active_loan.id if active_loan else None,
        student_id=student.id if student else None,
        reported_by_user_id=actor_user_id,
        reported_at=datetime.now(timezone.utc),
        reason=cleaned_reason,
        status=LossStatus.LOST,
    )
    session.add(loss_record)
    session.flush()

    created_fine: Optional[Fine] = None
    if student is not None:
        settings = ensure_default_settings(session)
        lost_amount, detail = calculate_lost_fine(Decimal(book.price), settings)
        created_fine = create_fine_record(
            session,
            student=student,
            fine_type=FineType.LOST,
            amount=lost_amount,
            calculation_detail=detail,
            actor_user_id=actor_user_id,
            loan_id=active_loan.id if active_loan else None,
            loss_record_id=loss_record.id,
            book=book,
        )

    who = f" (held by {student.full_name}, {student.roll_number})" if student else " (shelf inventory)"
    log_activity(
        session,
        action=ActivityAction.BOOK_LOST,
        actor_user_id=actor_user_id,
        student=student,
        book=book,
        copy=copy,
        summary=f"Marked '{book.title}' ({copy.accession_no}) as LOST{who}. Reason: {cleaned_reason}",
    )
    session.commit()
    session.refresh(loss_record)
    return loss_record, created_fine


def recover_lost_copy(
    session: Session,
    *,
    loss_record_id: int,
    condition: BookCondition,
    waive_unpaid_loss_fine: bool,
    recovery_notes: str,
    actor_user_id: int,
) -> LossRecord:
    """Recover a previously lost physical copy and optionally waive its unpaid replacement fine."""
    loss_record = session.get(LossRecord, loss_record_id)
    if loss_record is None:
        raise ValueError("Loss record not found.")
    if loss_record.status != LossStatus.LOST:
        raise ValueError("This loss record has already been recovered.")

    copy = session.get(BookCopy, loss_record.copy_id)
    book = session.get(Book, copy.book_id) if copy else None
    student = session.get(Student, loss_record.student_id) if loss_record.student_id else None
    if copy is None or book is None:
        raise ValueError("Linked book copy not found.")

    now = datetime.now(timezone.utc)
    loss_record.status = LossStatus.RECOVERED
    loss_record.recovered_at = now
    loss_record.recovered_by_user_id = actor_user_id
    loss_record.recovered_condition = condition
    loss_record.recovery_notes = recovery_notes.strip() or None
    session.add(loss_record)

    copy.condition = condition
    copy.status = CopyStatus.AVAILABLE if condition == BookCondition.GOOD else CopyStatus.DAMAGED
    session.add(copy)

    if loss_record.loan_id:
        loan = session.get(Loan, loss_record.loan_id)
        if loan and loan.status == LoanStatus.LOST:
            loan.status = LoanStatus.RETURNED
            loan.returned_at = now
            loan.returned_to_user_id = actor_user_id
            loan.return_condition = condition
            session.add(loan)

    if waive_unpaid_loss_fine:
        unpaid_loss_fines = session.exec(
            select(Fine).where(
                Fine.loss_record_id == loss_record.id,
                Fine.status == FineStatus.UNPAID,
            )
        ).all()
        for fine in unpaid_loss_fines:
            fine.status = FineStatus.WAIVED
            fine.waived_at = now
            fine.waive_reason = "Auto-waived on book recovery."
            fine.handled_by_user_id = actor_user_id
            session.add(fine)
            log_activity(
                session,
                action=ActivityAction.FINE_WAIVED,
                actor_user_id=actor_user_id,
                student=student,
                book=book,
                copy=copy,
                summary=f"Auto-waived loss fine {fine.receipt_no} upon recovery of {copy.accession_no}.",
            )

    log_activity(
        session,
        action=ActivityAction.BOOK_RECOVERED,
        actor_user_id=actor_user_id,
        student=student,
        book=book,
        copy=copy,
        summary=(
            f"Recovered lost copy '{book.title}' ({copy.accession_no}) in '{condition.value}' condition."
        ),
    )
    session.commit()
    session.refresh(loss_record)
    return loss_record
