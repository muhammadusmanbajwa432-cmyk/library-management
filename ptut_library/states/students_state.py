"""Students directory and borrowing/fine profile state (Admin only)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import reflex as rx
from sqlmodel import asc, desc, select

from ptut_library.constants import DEPARTMENTS, DEPT_TO_FACULTY
from ptut_library.database import get_session
from ptut_library.models import (
    ActivityAction,
    Book,
    BookCopy,
    Fine,
    Loan,
    LoanStatus,
    Student,
    User,
    UserRole,
)
from ptut_library.services.audit_service import log_activity
from ptut_library.services.auth_service import require_admin
from ptut_library.services.fine_service import as_utc, get_student_unpaid_total
from ptut_library.services.student_service import archive_student
from ptut_library.states.auth_state import AuthState


class StudentsState(rx.State):
    """Manages student directory, filters, CRUD, and full history profile."""

    students: list[dict[str, str]] = []
    search_query: str = ""
    dept_filter: str = "All"
    section_filter: str = "All"
    semester_filter: str = "All"

    # Form modal state
    show_student_form: bool = False
    editing_student_id: int = 0
    f_roll: str = ""
    f_name: str = ""
    f_dept: str = DEPARTMENTS[0]
    f_semester: str = "1"
    f_section: str = "A"
    f_email: str = ""
    f_phone: str = ""

    # Archive confirmation
    show_archive_dialog: bool = False
    archive_target_id: int = 0
    archive_target_name: str = ""

    # Student profile view (/students/[student_id])
    profile_name: str = ""
    profile_roll: str = ""
    profile_faculty: str = ""
    profile_dept: str = ""
    profile_semester: str = ""
    profile_section: str = ""
    profile_email: str = ""
    profile_phone: str = ""
    profile_unpaid: str = "0.00"
    profile_active_count: int = 0
    profile_loans: list[dict[str, str]] = []
    profile_fines: list[dict[str, str]] = []
    profile_not_found: bool = False

    error_msg: str = ""
    success_msg: str = ""

    def clear_messages(self) -> None:
        self.error_msg = ""
        self.success_msg = ""

    def set_search_query(self, v: str) -> None: self.search_query = v
    def set_dept_filter(self, v: str) -> None: self.dept_filter = v
    def set_section_filter(self, v: str) -> None: self.section_filter = v
    def set_semester_filter(self, v: str) -> None: self.semester_filter = v

    def set_f_roll(self, v: str) -> None: self.f_roll = v
    def set_f_name(self, v: str) -> None: self.f_name = v
    def set_f_dept(self, v: str) -> None: self.f_dept = v
    def set_f_semester(self, v: str) -> None: self.f_semester = v
    def set_f_section(self, v: str) -> None: self.f_section = v
    def set_f_email(self, v: str) -> None: self.f_email = v
    def set_f_phone(self, v: str) -> None: self.f_phone = v

    def close_student_form(self) -> None:
        self.show_student_form = False

    async def load_students(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            stmt = (
                select(Student)
                .where(Student.is_archived == False)  # noqa: E712
                .order_by(asc(Student.roll_number))
            )
            if self.dept_filter != "All":
                stmt = stmt.where(Student.department == self.dept_filter)
            if self.section_filter != "All":
                stmt = stmt.where(Student.section == self.section_filter)
            if self.semester_filter == "Not set":
                stmt = stmt.where(Student.semester.is_(None))
            elif self.semester_filter != "All":
                stmt = stmt.where(Student.semester == int(self.semester_filter))
            rows = session.exec(stmt).all()

            q = self.search_query.strip().lower()
            items: list[dict[str, str]] = []
            for st in rows:
                if q and not (
                    q in st.full_name.lower()
                    or q in st.roll_number.lower()
                    or q in st.email.lower()
                    or q in st.department.lower()
                ):
                    continue
                active_loans = session.exec(
                    select(Loan).where(
                        Loan.student_id == st.id,
                        Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE]),
                    )
                ).all()
                unpaid = get_student_unpaid_total(session, st.id or 0)
                email_display = st.email.strip() if st.email and st.email.strip() else "—"
                phone_display = st.phone.strip() if st.phone and st.phone.strip() else "—"
                sem_display = f"Sem {st.semester}" if st.semester is not None else "—"
                items.append(
                    {
                        "id": str(st.id or 0),
                        "roll_number": st.roll_number,
                        "full_name": st.full_name,
                        "department": st.department,
                        "semester": str(st.semester) if st.semester is not None else "—",
                        "semester_label": sem_display,
                        "section": st.section,
                        "email": email_display,
                        "phone": phone_display,
                        "active_books": str(len(active_loans)),
                        "unpaid_fines": f"{unpaid:.2f}",
                    }
                )
            self.students = items
        return None

    def open_add_student(self) -> None:
        self.clear_messages()
        self.editing_student_id = 0
        self.f_roll = ""
        self.f_name = ""
        self.f_dept = DEPARTMENTS[0]
        self.f_semester = "Not set"
        self.f_section = "A"
        self.f_email = ""
        self.f_phone = ""
        self.show_student_form = True

    async def open_edit_student(self, student_id_str: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.clear_messages()
        with get_session() as session:
            st = session.get(Student, int(student_id_str))
            if st is None:
                self.error_msg = "Student not found."
                return None
            self.editing_student_id = st.id or 0
            self.f_roll = st.roll_number
            self.f_name = st.full_name
            self.f_dept = st.department
            self.f_semester = str(st.semester) if st.semester is not None else "Not set"
            self.f_section = st.section
            self.f_email = st.email or ""
            self.f_phone = st.phone or ""
            self.show_student_form = True
        return None

    async def save_student(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        roll = self.f_roll.strip().upper()
        if not roll or not self.f_name.strip():
            self.error_msg = "Roll number and full name are required."
            return
        sem: int | None = None
        if self.f_semester not in ("", "Not set"):
            try:
                parsed_sem = int(self.f_semester)
                if not (1 <= parsed_sem <= 8):
                    raise ValueError()
                sem = parsed_sem
            except ValueError:
                self.error_msg = "Semester must be between 1 and 8, or left unset."
                return

        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                dup = session.exec(select(Student).where(Student.roll_number == roll)).first()
                if dup and dup.id != self.editing_student_id:
                    self.error_msg = f"Student roll number '{roll}' already exists."
                    return

                faculty = DEPT_TO_FACULTY.get(self.f_dept, "Faculty of Business and Information Technology")
                if self.editing_student_id:
                    st = session.get(Student, self.editing_student_id)
                    if st is None:
                        self.error_msg = "Student not found."
                        return
                    st.roll_number = roll
                    st.full_name = self.f_name.strip()
                    st.department = self.f_dept
                    st.faculty = faculty
                    st.semester = sem
                    st.section = self.f_section.strip().upper()
                    st.email = self.f_email.strip().lower()
                    st.phone = self.f_phone.strip()
                    st.updated_at = datetime.now(timezone.utc)
                    session.add(st)
                    log_activity(
                        session,
                        action=ActivityAction.STUDENT_UPDATED,
                        actor_user_id=admin.id or 0,
                        student=st,
                        summary=f"Updated profile for {st.full_name} ({st.roll_number}).",
                    )
                    session.commit()
                    self.success_msg = f"Updated {st.full_name}."
                else:
                    st = Student(
                        roll_number=roll,
                        full_name=self.f_name.strip(),
                        faculty=faculty,
                        department=self.f_dept,
                        semester=sem,
                        section=self.f_section.strip().upper(),
                        email=self.f_email.strip().lower(),
                        phone=self.f_phone.strip(),
                    )
                    session.add(st)
                    session.flush()
                    log_activity(
                        session,
                        action=ActivityAction.STUDENT_ADDED,
                        actor_user_id=admin.id or 0,
                        student=st,
                        summary=f"Registered student {st.full_name} ({st.roll_number}, {st.department} Sec {st.section}).",
                    )
                    session.commit()
                    self.success_msg = f"Registered {st.full_name}."

            self.show_student_form = False
            await self.load_students()
        except PermissionError as exc:
            self.error_msg = str(exc)

    def prompt_archive_student(self, student_id_str: str, name: str) -> None:
        self.clear_messages()
        self.archive_target_id = int(student_id_str)
        self.archive_target_name = name
        self.show_archive_dialog = True

    def close_archive_dialog(self) -> None:
        self.show_archive_dialog = False

    async def confirm_archive_student(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        self.show_archive_dialog = False
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                student = archive_student(
                    session, student_id=self.archive_target_id, actor_user_id=admin.id or 0
                )
                self.success_msg = f"Archived {student.full_name}. Their history is preserved."
            await self.load_students()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)

    async def load_profile(self):
        """Load full borrowing & fine history for /students/[student_id]."""
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        raw_id = self.router.page.params.get("student_id", "")
        try:
            sid = int(str(raw_id))
        except ValueError:
            self.profile_not_found = True
            return None

        with get_session() as session:
            st = session.get(Student, sid)
            if st is None:
                self.profile_not_found = True
                return None

            self.profile_not_found = False
            self.profile_name = st.full_name
            self.profile_roll = st.roll_number
            self.profile_faculty = st.faculty
            self.profile_dept = st.department
            self.profile_semester = f"Semester {st.semester}" if st.semester is not None else "Semester —"
            self.profile_section = st.section
            self.profile_email = st.email.strip() if st.email and st.email.strip() else "—"
            self.profile_phone = st.phone.strip() if st.phone and st.phone.strip() else "—"
            self.profile_unpaid = f"{get_student_unpaid_total(session, st.id or 0):.2f}"

            loans = session.exec(
                select(Loan).where(Loan.student_id == st.id).order_by(desc(Loan.issued_at))
            ).all()
            self.profile_active_count = sum(
                1 for ln in loans if ln.status in (LoanStatus.ISSUED, LoanStatus.OVERDUE)
            )
            loan_rows: list[dict[str, str]] = []
            for ln in loans:
                cp = session.get(BookCopy, ln.copy_id)
                bk = session.get(Book, cp.book_id) if cp else None
                issuer = session.get(User, ln.issued_by_user_id) if ln.issued_by_user_id else None
                receiver = session.get(User, ln.returned_to_user_id) if ln.returned_to_user_id else None
                issuer_label = (
                    f"{issuer.full_name} (@{issuer.username})"
                    if issuer and issuer.username
                    else (issuer.full_name if issuer else "—")
                )
                receiver_label = (
                    f"{receiver.full_name} (@{receiver.username})"
                    if receiver and receiver.username
                    else (receiver.full_name if receiver else "—")
                )
                loan_rows.append(
                    {
                        "id": str(ln.id or 0),
                        "title": bk.title if bk else "—",
                        "accession_no": cp.accession_no if cp else "—",
                        "issued_by": issuer_label,
                        "returned_to": receiver_label,
                        "issued_at": as_utc(ln.issued_at).strftime("%d %b %Y · %H:%M"),
                        "due_date": as_utc(ln.due_date).strftime("%d %b %Y"),
                        "returned_at": as_utc(ln.returned_at).strftime("%d %b %Y · %H:%M") if ln.returned_at else "—",
                        "condition": ln.return_condition.value if ln.return_condition else "—",
                        "status": ln.status.value,
                    }
                )
            self.profile_loans = loan_rows

            fines = session.exec(
                select(Fine).where(Fine.student_id == st.id).order_by(desc(Fine.issued_at))
            ).all()
            self.profile_fines = [
                {
                    "receipt_no": f.receipt_no,
                    "fine_type": f.fine_type.value,
                    "amount": f"{Decimal(f.amount):.2f}",
                    "detail": f.calculation_detail,
                    "status": f.status.value,
                    "issued_at": as_utc(f.issued_at).strftime("%d %b %Y"),
                    "paid_at": as_utc(f.paid_at).strftime("%d %b %Y") if f.paid_at else "—",
                }
                for f in fines
            ]
        return None
