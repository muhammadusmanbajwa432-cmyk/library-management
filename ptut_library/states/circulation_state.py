"""Issue, Return (with live fine preview), and Lost/Recovery circulation state."""

from __future__ import annotations

from datetime import datetime, timezone

import reflex as rx
from sqlmodel import asc, desc, select

from ptut_library.database import ensure_default_settings, get_session
from ptut_library.models import (
    Book,
    BookCondition,
    BookCopy,
    CopyStatus,
    Loan,
    LoanStatus,
    LossRecord,
    LossStatus,
    Student,
    User,
    UserRole,
)
from ptut_library.services.auth_service import require_admin
from ptut_library.services.fine_service import as_utc
from ptut_library.services.lending_service import (
    check_student_eligibility,
    issue_book,
    mark_copy_lost,
    preview_return_fines,
    recover_lost_copy,
    refresh_overdue_statuses,
    return_book,
)
from ptut_library.states.auth_state import AuthState


class CirculationState(rx.State):
    """Handles issue desk, returns with condition fines, and lost-book recovery."""

    # Issue Desk
    student_options: list[str] = []
    student_map: dict[str, int] = {}
    copy_options: list[str] = []
    copy_map: dict[str, int] = {}
    selected_student_label: str = ""
    selected_copy_label: str = ""
    issue_notes: str = ""
    issue_loan_period_label: str = "14 days"

    elig_checked: bool = False
    elig_ok: bool = False
    elig_summary: str = ""
    elig_reasons: list[str] = []
    show_issue_confirm: bool = False

    # Return Desk
    active_loans: list[dict[str, str]] = []
    return_search: str = ""
    return_target_id: int = 0
    return_target_label: str = ""
    return_condition: str = "good"
    return_notes: str = ""
    show_return_dialog: bool = False
    preview_late_days: str = "0"
    preview_late_amount: str = "0.00"
    preview_late_detail: str = ""
    preview_damage_amount: str = "0.00"
    preview_damage_detail: str = ""
    preview_total_amount: str = "0.00"

    # Lost & Recovery Desk
    loss_records: list[dict[str, str]] = []
    report_lost_copy_options: list[str] = []
    report_lost_copy_map: dict[str, int] = {}
    lost_copy_label: str = ""
    lost_reason: str = ""
    show_report_lost_dialog: bool = False

    recover_target_id: int = 0
    recover_target_label: str = ""
    recover_condition: str = "good"
    recover_waive_fine: bool = True
    recover_notes: str = ""
    show_recover_dialog: bool = False

    error_msg: str = ""
    success_msg: str = ""

    def clear_messages(self) -> None:
        self.error_msg = ""
        self.success_msg = ""

    def set_issue_notes(self, v: str) -> None: self.issue_notes = v
    def set_return_search(self, v: str) -> None: self.return_search = v
    def set_return_notes(self, v: str) -> None: self.return_notes = v
    def set_lost_copy_label(self, v: str) -> None: self.lost_copy_label = v
    def set_lost_reason(self, v: str) -> None: self.lost_reason = v
    def set_recover_condition(self, v: str) -> None: self.recover_condition = v
    def set_recover_waive_fine(self, v: bool) -> None: self.recover_waive_fine = v
    def set_recover_notes(self, v: str) -> None: self.recover_notes = v

    def close_issue_confirm(self) -> None: self.show_issue_confirm = False
    def close_return_dialog(self) -> None: self.show_return_dialog = False
    def close_report_lost_dialog(self) -> None: self.show_report_lost_dialog = False
    def close_recover_dialog(self) -> None: self.show_recover_dialog = False

    async def load_issue_desk(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            refresh_overdue_statuses(session)
            cfg = ensure_default_settings(session)
            self.issue_loan_period_label = f"{cfg.loan_period_days} days"

            students = session.exec(
                select(Student)
                .where(Student.is_archived == False)  # noqa: E712
                .order_by(asc(Student.roll_number))
            ).all()
            s_opts: list[str] = []
            s_map: dict[str, int] = {}
            for st in students:
                lbl = f"{st.roll_number} — {st.full_name} ({st.department} · Sec {st.section})"
                s_opts.append(lbl)
                s_map[lbl] = st.id or 0
            self.student_options = s_opts
            self.student_map = s_map

            copies = session.exec(
                select(BookCopy)
                .where(BookCopy.status == CopyStatus.AVAILABLE)
                .order_by(asc(BookCopy.accession_no))
            ).all()
            c_opts: list[str] = []
            c_map: dict[str, int] = {}
            for cp in copies:
                bk = session.get(Book, cp.book_id)
                if bk and not bk.is_archived:
                    lbl = f"{cp.accession_no} — {bk.title} ({bk.shelf_location})"
                    c_opts.append(lbl)
                    c_map[lbl] = cp.id or 0
            self.copy_options = c_opts
            self.copy_map = c_map
        return None

    async def set_selected_student(self, label: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.selected_student_label = label
        self.clear_messages()
        sid = self.student_map.get(label)
        if not sid:
            self.elig_checked = False
            return None
        with get_session() as session:
            res = check_student_eligibility(session, sid)
            self.elig_checked = True
            self.elig_ok = res.eligible
            self.elig_summary = (
                f"Active loans: {res.active_count}/{res.max_allowed} · "
                f"Overdue: {res.overdue_count} · Unpaid fines: Rs. {res.unpaid_total:.2f}"
            )
            self.elig_reasons = res.reasons
        return None

    def set_selected_copy(self, label: str) -> None:
        self.selected_copy_label = label
        self.clear_messages()

    def prompt_issue_confirm(self) -> None:
        self.clear_messages()
        if not self.selected_student_label or self.selected_student_label not in self.student_map:
            self.error_msg = "Please select a student first."
            return
        if not self.selected_copy_label or self.selected_copy_label not in self.copy_map:
            self.error_msg = "Please select an available physical copy."
            return
        if self.elig_checked and not self.elig_ok:
            self.error_msg = "Student is currently blocked from borrowing. Resolve listed issues first."
            return
        self.show_issue_confirm = True

    async def confirm_issue_book(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        sid = self.student_map.get(self.selected_student_label)
        cid = self.copy_map.get(self.selected_copy_label)
        if not sid or not cid:
            self.error_msg = "Select a valid student and copy."
            self.show_issue_confirm = False
            return

        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                loan = issue_book(
                    session,
                    student_id=sid,
                    copy_id=cid,
                    actor_user_id=admin.id or 0,
                    notes=self.issue_notes,
                )
                self.success_msg = (
                    f"Book issued successfully. Due date: {as_utc(loan.due_date).strftime('%d %b %Y')}."
                )
            self.show_issue_confirm = False
            self.selected_copy_label = ""
            self.issue_notes = ""
            await self.load_issue_desk()
            if self.selected_student_label in self.student_map:
                await self.set_selected_student(self.selected_student_label)
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            self.show_issue_confirm = False

    async def load_returns_desk(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            refresh_overdue_statuses(session)
            loans = session.exec(
                select(Loan)
                .where(Loan.status.in_([LoanStatus.ISSUED, LoanStatus.OVERDUE]))
                .order_by(asc(Loan.due_date))
            ).all()
            q = self.return_search.strip().lower()
            rows: list[dict[str, str]] = []
            now = datetime.now(timezone.utc).date()
            for ln in loans:
                st = session.get(Student, ln.student_id)
                cp = session.get(BookCopy, ln.copy_id)
                bk = session.get(Book, cp.book_id) if cp else None
                if not st or not cp or not bk:
                    continue
                if q and not (
                    q in st.full_name.lower()
                    or q in st.roll_number.lower()
                    or q in bk.title.lower()
                    or q in cp.accession_no.lower()
                ):
                    continue
                late_days = max(0, (now - as_utc(ln.due_date).date()).days)
                issuer = session.get(User, ln.issued_by_user_id) if ln.issued_by_user_id else None
                issuer_label = (
                    f"{issuer.full_name} (@{issuer.username})"
                    if issuer and issuer.username
                    else (issuer.full_name if issuer else "—")
                )
                rows.append(
                    {
                        "id": str(ln.id or 0),
                        "title": bk.title,
                        "accession_no": cp.accession_no,
                        "student_name": st.full_name,
                        "roll_number": st.roll_number,
                        "dept_sec": f"{st.department} · Sec {st.section}",
                        "issued_by": issuer_label,
                        "issued_at": as_utc(ln.issued_at).strftime("%d %b %Y · %H:%M"),
                        "due_date": as_utc(ln.due_date).strftime("%d %b %Y"),
                        "late_days": str(late_days),
                        "status": ln.status.value,
                    }
                )
            self.active_loans = rows
        return None

    async def open_return_dialog(self, loan_id_str: str, label: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.clear_messages()
        self.return_target_id = int(loan_id_str)
        self.return_target_label = label
        self.return_condition = "good"
        self.return_notes = ""
        self._update_return_preview()
        self.show_return_dialog = True
        return None

    async def set_return_condition(self, value: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.return_condition = value
        self._update_return_preview()
        return None

    def _update_return_preview(self) -> None:
        if not self.return_target_id:
            return
        with get_session() as session:
            preview = preview_return_fines(
                session,
                self.return_target_id,
                BookCondition(self.return_condition),
            )
            self.preview_late_days = str(preview["late_days"])
            self.preview_late_amount = str(preview["late_amount"])
            self.preview_late_detail = str(preview["late_detail"])
            self.preview_damage_amount = str(preview["damage_amount"])
            self.preview_damage_detail = str(preview["damage_detail"])
            self.preview_total_amount = str(preview["total_amount"])

    async def confirm_return_book(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                _loan, fines = return_book(
                    session,
                    loan_id=self.return_target_id,
                    condition=BookCondition(self.return_condition),
                    actor_user_id=admin.id or 0,
                    notes=self.return_notes,
                )
                if fines:
                    receipts = ", ".join(f.receipt_no for f in fines)
                    self.success_msg = f"Book returned. Fine(s) created: {receipts}. View them under Fines."
                else:
                    self.success_msg = "Book returned on time in good condition with no fine."
            self.show_return_dialog = False
            await self.load_returns_desk()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            self.show_return_dialog = False

    async def load_lost_desk(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            recs = session.exec(select(LossRecord).order_by(desc(LossRecord.reported_at))).all()
            rows: list[dict[str, str]] = []
            for rec in recs:
                cp = session.get(BookCopy, rec.copy_id)
                bk = session.get(Book, cp.book_id) if cp else None
                st = session.get(Student, rec.student_id) if rec.student_id else None
                rows.append(
                    {
                        "id": str(rec.id or 0),
                        "accession_no": cp.accession_no if cp else "—",
                        "title": bk.title if bk else "—",
                        "student": f"{st.full_name} ({st.roll_number})" if st else "Shelf Inventory",
                        "reason": rec.reason,
                        "status": rec.status.value,
                        "reported_at": as_utc(rec.reported_at).strftime("%d %b %Y"),
                        "recovered_at": as_utc(rec.recovered_at).strftime("%d %b %Y") if rec.recovered_at else "—",
                        "recovered_condition": rec.recovered_condition.value if rec.recovered_condition else "—",
                    }
                )
            self.loss_records = rows

            eligible_copies = session.exec(
                select(BookCopy)
                .where(BookCopy.status.in_([CopyStatus.AVAILABLE, CopyStatus.ISSUED, CopyStatus.DAMAGED]))
                .order_by(asc(BookCopy.accession_no))
            ).all()
            opts: list[str] = []
            cmap: dict[str, int] = {}
            for cp in eligible_copies:
                bk = session.get(Book, cp.book_id)
                if bk:
                    lbl = f"{cp.accession_no} — {bk.title} ({cp.status.value})"
                    opts.append(lbl)
                    cmap[lbl] = cp.id or 0
            self.report_lost_copy_options = opts
            self.report_lost_copy_map = cmap
        return None

    def open_report_lost(self) -> None:
        self.clear_messages()
        self.lost_copy_label = ""
        self.lost_reason = ""
        self.show_report_lost_dialog = True

    async def confirm_report_lost(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        cid = self.report_lost_copy_map.get(self.lost_copy_label)
        if not cid:
            self.error_msg = "Please select a physical copy."
            return
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                _rec, fine = mark_copy_lost(
                    session,
                    copy_id=cid,
                    reason=self.lost_reason,
                    actor_user_id=admin.id or 0,
                )
                if fine:
                    self.success_msg = f"Copy marked LOST. Replacement fine {fine.receipt_no} (Rs. {fine.amount:.2f}) created."
                else:
                    self.success_msg = "Shelf copy marked LOST."
            self.show_report_lost_dialog = False
            await self.load_lost_desk()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)

    def open_recover_dialog(self, loss_id_str: str, label: str) -> None:
        self.clear_messages()
        self.recover_target_id = int(loss_id_str)
        self.recover_target_label = label
        self.recover_condition = "good"
        self.recover_waive_fine = True
        self.recover_notes = ""
        self.show_recover_dialog = True

    async def confirm_recover_copy(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                recover_lost_copy(
                    session,
                    loss_record_id=self.recover_target_id,
                    condition=BookCondition(self.recover_condition),
                    waive_unpaid_loss_fine=self.recover_waive_fine,
                    recovery_notes=self.recover_notes,
                    actor_user_id=admin.id or 0,
                )
                self.success_msg = f"Recovered {self.recover_target_label} and returned it to inventory."
            self.show_recover_dialog = False
            await self.load_lost_desk()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            self.show_recover_dialog = False
