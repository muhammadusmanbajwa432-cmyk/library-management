"""Dashboard state for Admin overview and Student My Library portal."""

from __future__ import annotations

from decimal import Decimal

import reflex as rx
from sqlmodel import desc, func, select

from ptut_library.database import get_session
from ptut_library.models import (
    ActivityLog,
    Book,
    BookCopy,
    CopyStatus,
    Fine,
    FineStatus,
    Loan,
    LoanStatus,
    Student,
    UserRole,
)
from ptut_library.services.auth_service import get_student_for_user, get_user_by_token
from ptut_library.services.fine_service import as_utc, get_student_unpaid_total
from ptut_library.services.lending_service import refresh_overdue_statuses
from ptut_library.states.auth_state import AuthState


class DashboardState(rx.State):
    """Loads Admin KPIs/charts or Student-scoped personal summary."""

    # Admin Dashboard KPIs (4 live counts)
    available_books: int = 0
    total_issued: int = 0
    returned_books: int = 0
    pending_return: int = 0

    status_chart_data: list[dict[str, object]] = []
    dept_chart_data: list[dict[str, object]] = []
    recent_activity: list[dict[str, str]] = []

    # Student-scoped overview
    my_active_loans: list[dict[str, str]] = []
    my_loan_history: list[dict[str, str]] = []
    my_unpaid_total: str = "0.00"
    my_overdue_count: int = 0
    my_active_count: int = 0

    async def load_admin_dashboard(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            refresh_overdue_statuses(session)

            all_copies = session.exec(
                select(BookCopy).where(BookCopy.status != CopyStatus.ARCHIVED)
            ).all()
            available_copies = sum(1 for c in all_copies if c.status == CopyStatus.AVAILABLE)
            issued_copies = sum(1 for c in all_copies if c.status == CopyStatus.ISSUED)
            lost_copies = sum(1 for c in all_copies if c.status == CopyStatus.LOST)
            damaged_copies = sum(1 for c in all_copies if c.status == CopyStatus.DAMAGED)

            self.available_books = available_copies
            self.total_issued = int(
                session.exec(select(func.count(Loan.id))).one() or 0
            )
            self.returned_books = int(
                session.exec(
                    select(func.count(Loan.id)).where(Loan.status == LoanStatus.RETURNED)
                ).one()
                or 0
            )
            self.pending_return = int(
                session.exec(
                    select(func.count(Loan.id)).where(
                        Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE])
                    )
                ).one()
                or 0
            )

            self.status_chart_data = [
                {"status": "Available", "count": available_copies},
                {"status": "Issued", "count": issued_copies},
                {"status": "Damaged", "count": damaged_copies},
                {"status": "Lost", "count": lost_copies},
            ]

            dept_counts: dict[str, int] = {}
            loans = session.exec(
                select(Loan).where(Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE, LoanStatus.RETURNED]))
            ).all()
            for ln in loans:
                st = session.get(Student, ln.student_id)
                if st:
                    short_dept = st.department.replace(" Engineering Technology", "").replace(" Technology", "")
                    dept_counts[short_dept] = dept_counts.get(short_dept, 0) + 1
            self.dept_chart_data = [
                {"department": dept[:16], "loans": count}
                for dept, count in sorted(dept_counts.items(), key=lambda item: item[1], reverse=True)[:6]
            ]

            logs = session.exec(
                select(ActivityLog).order_by(desc(ActivityLog.created_at)).limit(8)
            ).all()
            self.recent_activity = [
                {
                    "id": str(lg.id or 0),
                    "action": lg.action.value.replace("_", " ").title(),
                    "summary": lg.summary,
                    "dept": lg.department or "General",
                    "time": as_utc(lg.created_at).strftime("%d %b %Y · %H:%M"),
                }
                for lg in logs
            ]
        return None

    async def load_student_overview(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")

        with get_session() as session:
            user = get_user_by_token(session, auth.session_token)
            if user is None:
                return rx.redirect("/login")
            refresh_overdue_statuses(session)
            student = get_student_for_user(session, user)
            if student is None or student.id is None:
                self.my_active_loans = []
                self.my_loan_history = []
                self.my_unpaid_total = "0.00"
                self.my_active_count = 0
                self.my_overdue_count = 0
                return None

            unpaid = get_student_unpaid_total(session, student.id)
            self.my_unpaid_total = f"{unpaid:.2f}"

            loans = session.exec(
                select(Loan)
                .where(Loan.student_id == student.id)
                .order_by(desc(Loan.issued_at))
            ).all()
            active: list[dict[str, str]] = []
            history: list[dict[str, str]] = []
            overdue_c = 0
            for ln in loans:
                cp = session.get(BookCopy, ln.copy_id)
                bk = session.get(Book, cp.book_id) if cp else None
                row = {
                    "id": str(ln.id or 0),
                    "title": bk.title if bk else "Unknown",
                    "accession_no": cp.accession_no if cp else "—",
                    "shelf": (cp.shelf_override or bk.shelf_location) if (cp and bk) else "—",
                    "issued_at": as_utc(ln.issued_at).strftime("%d %b %Y"),
                    "due_date": as_utc(ln.due_date).strftime("%d %b %Y"),
                    "returned_at": as_utc(ln.returned_at).strftime("%d %b %Y") if ln.returned_at else "—",
                    "status": ln.status.value,
                    "condition": ln.return_condition.value if ln.return_condition else "—",
                }
                if ln.status in (LoanStatus.ISSUED, LoanStatus.OVERDUE):
                    active.append(row)
                    if ln.status == LoanStatus.OVERDUE:
                        overdue_c += 1
                else:
                    history.append(row)

            self.my_active_loans = active
            self.my_loan_history = history
            self.my_active_count = len(active)
            self.my_overdue_count = overdue_c
        return None
