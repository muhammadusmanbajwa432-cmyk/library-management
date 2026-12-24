"""Student record rules shared by the Students page and tests."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Session, select

from ptut_library.models import ActivityAction, Loan, LoanStatus, Student
from ptut_library.services.audit_service import log_activity


def archive_student(session: Session, *, student_id: int, actor_user_id: int) -> Student:
    """Hide a student from the directory while keeping their full history."""
    student = session.get(Student, student_id)
    if student is None:
        raise ValueError("Student not found.")

    active_loan = session.exec(
        select(Loan).where(
            Loan.student_id == student_id,
            Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE]),
        )
    ).first()
    if active_loan is not None:
        raise ValueError(f"Cannot archive {student.full_name} while they hold active issued books.")

    student.is_archived = True
    student.updated_at = datetime.now(timezone.utc)
    session.add(student)
    log_activity(
        session,
        action=ActivityAction.STUDENT_ARCHIVED,
        actor_user_id=actor_user_id,
        student=student,
        summary=f"Archived student {student.full_name} ({student.roll_number}).",
    )
    session.commit()
    return student
