"""Lending, return, fine, and lost-book business rules."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest

from ptut_library.models import BookCondition, CopyStatus, FineStatus, FineType, Loan, LoanStatus
from ptut_library.services.fine_service import (
    get_student_unpaid_total,
    mark_fine_paid,
    waive_fine,
)
from ptut_library.services.lending_service import (
    check_student_eligibility,
    issue_book,
    mark_copy_lost,
    recover_lost_copy,
    return_book,
)


def _issue(library, copy_index: int = 0, student=None) -> Loan:
    return issue_book(
        library.session,
        student_id=(student or library.student).id,
        copy_id=library.copies[copy_index].id,
        actor_user_id=library.admin.id,
    )


def _make_overdue(library, loan: Loan, days: int) -> None:
    # Loans last 14 days, so moving the due date back 14 + days makes it `days` late.
    loan.due_date = loan.due_date - timedelta(days=14 + days)
    library.session.add(loan)
    library.session.commit()


def _return(library, loan: Loan, condition: BookCondition):
    return return_book(
        library.session, loan_id=loan.id, condition=condition, actor_user_id=library.admin.id
    )


def test_issuing_a_book_marks_the_copy_as_issued(library):
    loan = _issue(library)
    assert loan.status == LoanStatus.ISSUED
    assert (loan.due_date - loan.issued_at).days == 14
    assert library.copies[0].status == CopyStatus.ISSUED


def test_a_copy_already_on_loan_cannot_be_issued_again(library):
    _issue(library)
    with pytest.raises(ValueError, match="not available"):
        _issue(library, student=library.other_student)


def test_student_cannot_borrow_more_than_three_books(library):
    for index in range(3):
        _issue(library, index)
    with pytest.raises(ValueError, match="Maximum borrowing limit"):
        _issue(library, 3)


def test_student_with_an_overdue_book_cannot_borrow(library):
    _make_overdue(library, _issue(library), days=1)
    result = check_student_eligibility(library.session, library.student.id)
    assert not result.eligible
    assert result.overdue_count == 1


def test_returning_on_time_in_good_condition_creates_no_fine(library):
    loan, fines = _return(library, _issue(library), BookCondition.GOOD)
    assert fines == []
    assert loan.status == LoanStatus.RETURNED
    assert library.copies[0].status == CopyStatus.AVAILABLE


@pytest.mark.parametrize(
    ("condition", "expected"),
    [(BookCondition.DAMAGED, Decimal("250.00")), (BookCondition.TORN, Decimal("500.00"))],
)
def test_damage_fine_is_a_percentage_of_the_book_price(library, condition, expected):
    _, fines = _return(library, _issue(library), condition)
    assert [(f.fine_type, f.amount) for f in fines] == [(FineType.DAMAGE, expected)]
    assert library.copies[0].status == CopyStatus.DAMAGED


def test_late_and_damage_fines_are_recorded_separately(library):
    loan = _issue(library)
    _make_overdue(library, loan, days=5)
    _, fines = _return(library, loan, BookCondition.DAMAGED)
    amounts = {f.fine_type: f.amount for f in fines}
    late = amounts[FineType.LATE]
    # Rs. 10 per day; a started day may count as a full day.
    assert late in (Decimal("50.00"), Decimal("60.00"))
    assert amounts[FineType.DAMAGE] == Decimal("250.00")
    assert get_student_unpaid_total(library.session, library.student.id) == late + Decimal("250.00")


def test_unpaid_fine_blocks_borrowing_until_it_is_paid(library):
    _, (fine,) = _return(library, _issue(library), BookCondition.TORN)
    assert not check_student_eligibility(library.session, library.student.id).eligible
    mark_fine_paid(library.session, fine.id, library.admin.id)
    assert check_student_eligibility(library.session, library.student.id).eligible
    with pytest.raises(ValueError, match="Only unpaid fines"):
        mark_fine_paid(library.session, fine.id, library.admin.id)


def test_waiving_a_fine_requires_a_reason(library):
    _, (fine,) = _return(library, _issue(library), BookCondition.TORN)
    with pytest.raises(ValueError, match="reason"):
        waive_fine(library.session, fine.id, "  ", library.admin.id)
    assert waive_fine(library.session, fine.id, "Approved", library.admin.id).status == FineStatus.WAIVED


def test_lost_book_is_charged_then_waived_when_recovered(library):
    _issue(library)
    copy = library.copies[0]
    loss, fine = mark_copy_lost(
        library.session, copy_id=copy.id, reason="Left on bus", actor_user_id=library.admin.id
    )
    assert fine.amount == Decimal("1500.00")  # price 1000 + processing 500
    assert copy.status == CopyStatus.LOST

    recover_lost_copy(
        library.session,
        loss_record_id=loss.id,
        condition=BookCondition.GOOD,
        waive_unpaid_loss_fine=True,
        recovery_notes="",
        actor_user_id=library.admin.id,
    )
    assert copy.status == CopyStatus.AVAILABLE
    assert get_student_unpaid_total(library.session, library.student.id) == Decimal("0.00")
