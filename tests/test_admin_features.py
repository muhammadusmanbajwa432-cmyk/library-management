"""Login, student archiving, receipt details, and sample-data reset."""

from __future__ import annotations

import pytest
from sqlmodel import func, select

from ptut_library.models import (
    ActivityAction,
    ActivityLog,
    Book,
    BookCondition,
    LibrarySettings,
    Loan,
    Student,
    User,
)
from ptut_library.roster_data import PDF_STUDENT_ROSTER
from ptut_library.seed import reset_sample_data
from ptut_library.services.auth_service import (
    authenticate_user,
    create_session_token,
    require_admin,
    revoke_session_token,
)
from ptut_library.services.fine_service import get_receipt_details
from ptut_library.services.lending_service import (
    check_student_eligibility,
    issue_book,
    mark_copy_lost,
    return_book,
)
from ptut_library.services.student_service import archive_student


def _issue(library):
    return issue_book(
        library.session,
        student_id=library.student.id,
        copy_id=library.copies[0].id,
        actor_user_id=library.admin.id,
    )


def test_login_accepts_only_the_correct_password(library):
    assert authenticate_user(library.session, "TestAdmin", "testpass123").id == library.admin.id
    assert authenticate_user(library.session, "testadmin", "wrong-password") is None
    assert library.admin.password_hash != "testpass123"


def test_logged_out_session_loses_admin_access(library):
    token = create_session_token(library.session, library.admin.id)
    assert require_admin(library.session, token).id == library.admin.id
    revoke_session_token(library.session, token)
    with pytest.raises(PermissionError):
        require_admin(library.session, token)


def test_archived_student_is_kept_but_cannot_borrow(library):
    archive_student(library.session, student_id=library.student.id, actor_user_id=library.admin.id)
    assert library.session.get(Student, library.student.id).is_archived
    assert not check_student_eligibility(library.session, library.student.id).eligible
    actions = library.session.exec(select(ActivityLog.action)).all()
    assert ActivityAction.STUDENT_ARCHIVED in actions


def test_student_holding_a_book_cannot_be_archived(library):
    _issue(library)
    with pytest.raises(ValueError, match="active issued books"):
        archive_student(
            library.session, student_id=library.student.id, actor_user_id=library.admin.id
        )
    assert not library.student.is_archived


def test_archiving_an_unknown_student_is_rejected(library):
    with pytest.raises(ValueError, match="not found"):
        archive_student(library.session, student_id=9999, actor_user_id=library.admin.id)


def test_receipt_shows_student_book_and_amount(library):
    _, (fine,) = return_book(
        library.session,
        loan_id=_issue(library).id,
        condition=BookCondition.DAMAGED,
        actor_user_id=library.admin.id,
    )
    receipt = get_receipt_details(library.session, fine)
    assert receipt["receipt_no"] == fine.receipt_no
    assert receipt["student_name"] == "First Student"
    assert receipt["book_title"] == "Test Book"
    assert receipt["accession_no"] == "ACC-1"
    assert receipt["amount"] == "250.00"
    assert receipt["status"] == "unpaid"


def test_reset_restores_sample_data_and_keeps_admin_logins(library):
    session = library.session
    loan = _issue(library)
    mark_copy_lost(session, copy_id=loan.copy_id, reason="Test", actor_user_id=library.admin.id)
    settings = session.get(LibrarySettings, 1)
    settings.loan_period_days = 99
    session.add(settings)
    session.commit()

    reset_sample_data(session)
    reset_sample_data(session)  # running it twice must be safe

    assert session.exec(select(Book).where(Book.title == "Test Book")).first() is None
    assert session.exec(select(func.count(Book.id))).one() == 16
    assert session.exec(select(func.count(Student.id))).one() == 14 + len(PDF_STUDENT_ROSTER)
    assert session.exec(select(func.count(Loan.id))).one() > 0
    assert session.get(LibrarySettings, 1).loan_period_days == 14
    assert session.exec(select(User.username)).all() == ["testadmin"]


def test_failed_reset_leaves_existing_records_untouched(library, monkeypatch):
    def fail(_session):
        raise RuntimeError("seeding failed")

    monkeypatch.setattr("ptut_library.seed._add_sample_records", fail)
    with pytest.raises(RuntimeError):
        reset_sample_data(library.session)
    library.session.rollback()
    assert library.session.exec(select(Book.title)).all() == ["Test Book"]
