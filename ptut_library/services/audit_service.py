"""Append-only activity log writer for full PTUT auditability."""

from __future__ import annotations

from typing import Optional

from sqlmodel import Session

from ptut_library.models import ActivityAction, ActivityLog, Book, BookCopy, Student


def log_activity(
    session: Session,
    *,
    action: ActivityAction,
    actor_user_id: Optional[int],
    summary: str,
    student: Optional[Student] = None,
    book: Optional[Book] = None,
    copy: Optional[BookCopy] = None,
    department: Optional[str] = None,
    section: Optional[str] = None,
) -> ActivityLog:
    """Insert an immutable activity log row inside the current transaction."""
    entry = ActivityLog(
        action=action,
        actor_user_id=actor_user_id,
        student_id=student.id if student else None,
        book_id=book.id if book else (copy.book_id if copy else None),
        copy_id=copy.id if copy else None,
        department=department or (student.department if student else None),
        section=section or (student.section if student else None),
        summary=summary,
    )
    session.add(entry)
    return entry
