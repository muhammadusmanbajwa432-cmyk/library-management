"""Activity Log, Reports (ReportLab PDF + openpyxl Excel), and Settings state."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

import reflex as rx
from sqlmodel import desc, select

from ptut_library.database import ensure_default_settings, get_session
from ptut_library.models import (
    ActivityAction,
    ActivityLog,
    Book,
    BookCopy,
    CopyStatus,
    Fine,
    FineStatus,
    Loan,
    LoanStatus,
    LossRecord,
    Student,
    User,
    UserRole,
)
from ptut_library.seed import reset_sample_data
from ptut_library.services.audit_service import log_activity
from ptut_library.services.auth_service import require_admin
from ptut_library.services.fine_service import as_utc
from ptut_library.services.lending_service import refresh_overdue_statuses
from ptut_library.services.report_service import generate_report_excel, generate_report_pdf
from ptut_library.states.auth_state import AuthState


class AdminState(rx.State):
    """Handles Activity Log filters, exportable PDF/Excel Reports, and Settings."""

    # Activity Log
    activity_rows: list[dict[str, str]] = []
    act_search: str = ""
    act_dept: str = "All"
    act_section: str = "All"
    act_action: str = "All"
    act_from: str = ""
    act_to: str = ""

    # Reports
    report_type: str = "issued"  # issued | overdue | lost | damaged | fines
    rep_dept: str = "All"
    rep_from: str = ""
    rep_to: str = ""
    report_headers: list[str] = []
    report_rows: list[list[str]] = []
    report_summary: str = ""

    # Settings
    s_loan_period: str = "14"
    s_max_books: str = "3"
    s_late_rate: str = "10.00"
    s_damage_pct: str = "25.00"
    s_torn_pct: str = "50.00"
    s_lost_charge: str = "500.00"
    s_block_overdue: bool = True
    s_block_unpaid: bool = True
    s_updated_at: str = ""
    show_reset_dialog: bool = False

    error_msg: str = ""
    success_msg: str = ""

    def clear_messages(self) -> None:
        self.error_msg = ""
        self.success_msg = ""

    def set_act_search(self, v: str) -> None: self.act_search = v
    def set_act_dept(self, v: str) -> None: self.act_dept = v
    def set_act_section(self, v: str) -> None: self.act_section = v
    def set_act_action(self, v: str) -> None: self.act_action = v
    def set_act_from(self, v: str) -> None: self.act_from = v
    def set_act_to(self, v: str) -> None: self.act_to = v

    def set_report_type(self, v: str) -> None: self.report_type = v
    def set_rep_dept(self, v: str) -> None: self.rep_dept = v
    def set_rep_from(self, v: str) -> None: self.rep_from = v
    def set_rep_to(self, v: str) -> None: self.rep_to = v

    def set_s_loan_period(self, v: str) -> None: self.s_loan_period = v
    def set_s_max_books(self, v: str) -> None: self.s_max_books = v
    def set_s_late_rate(self, v: str) -> None: self.s_late_rate = v
    def set_s_damage_pct(self, v: str) -> None: self.s_damage_pct = v
    def set_s_torn_pct(self, v: str) -> None: self.s_torn_pct = v
    def set_s_lost_charge(self, v: str) -> None: self.s_lost_charge = v
    def set_s_block_overdue(self, v: bool) -> None: self.s_block_overdue = v
    def set_s_block_unpaid(self, v: bool) -> None: self.s_block_unpaid = v

    def _parse_date(self, raw: str) -> date | None:
        raw = raw.strip()
        if not raw:
            return None
        try:
            return date.fromisoformat(raw)
        except ValueError:
            return None

    async def load_activity(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")

        with get_session() as session:
            stmt = select(ActivityLog).order_by(desc(ActivityLog.created_at)).limit(300)
            if self.act_dept != "All":
                stmt = stmt.where(ActivityLog.department == self.act_dept)
            if self.act_section != "All":
                stmt = stmt.where(ActivityLog.section == self.act_section)
            if self.act_action != "All":
                stmt = stmt.where(ActivityLog.action == ActivityAction(self.act_action))

            d_from = self._parse_date(self.act_from)
            d_to = self._parse_date(self.act_to)
            q = self.act_search.strip().lower()
            rows: list[dict[str, str]] = []
            for lg in session.exec(stmt).all():
                log_date = as_utc(lg.created_at).date()
                if d_from and log_date < d_from:
                    continue
                if d_to and log_date > d_to:
                    continue
                actor = session.get(User, lg.actor_user_id) if lg.actor_user_id else None
                st = session.get(Student, lg.student_id) if lg.student_id else None
                cp = session.get(BookCopy, lg.copy_id) if lg.copy_id else None
                if q and not (
                    q in lg.summary.lower()
                    or (st and (q in st.full_name.lower() or q in st.roll_number.lower()))
                    or (cp and q in cp.accession_no.lower())
                ):
                    continue
                actor_label = (
                    f"{actor.full_name} (@{actor.username})"
                    if actor and actor.username
                    else (actor.full_name if actor else "Legacy / System")
                )
                rows.append(
                    {
                        "id": str(lg.id or 0),
                        "action": lg.action.value.replace("_", " ").title(),
                        "summary": lg.summary,
                        "actor": actor_label,
                        "student": f"{st.full_name} ({st.roll_number})" if st else "—",
                        "dept_sec": f"{lg.department or '—'} / {lg.section or '—'}",
                        "time": as_utc(lg.created_at).strftime("%d %b %Y · %H:%M"),
                    }
                )
            self.activity_rows = rows
        return None

    def _build_report_data(self) -> tuple[str, str, list[str], list[list[str]], str]:
        d_from = self._parse_date(self.rep_from)
        d_to = self._parse_date(self.rep_to)
        range_label = f"{self.rep_from or 'Start'} to {self.rep_to or 'Today'}"
        if self.rep_dept != "All":
            range_label = f"{range_label} | Dept: {self.rep_dept}"

        with get_session() as session:
            refresh_overdue_statuses(session)
            if self.report_type in ("issued", "overdue"):
                target_status = (
                    [LoanStatus.ISSUED, LoanStatus.OVERDUE]
                    if self.report_type == "issued"
                    else [LoanStatus.OVERDUE]
                )
                title = "Issued Books Report" if self.report_type == "issued" else "Overdue Books Report"
                headers = ["Accession No.", "Book Title", "Student", "Roll No.", "Department", "Issued", "Due Date", "Status"]
                loans = session.exec(select(Loan).where(Loan.status.in_(target_status)).order_by(desc(Loan.issued_at))).all()
                rows: list[list[str]] = []
                for ln in loans:
                    ld = as_utc(ln.issued_at).date()
                    if d_from and ld < d_from:
                        continue
                    if d_to and ld > d_to:
                        continue
                    st = session.get(Student, ln.student_id)
                    cp = session.get(BookCopy, ln.copy_id)
                    bk = session.get(Book, cp.book_id) if cp else None
                    if not st or not cp or not bk:
                        continue
                    if self.rep_dept != "All" and st.department != self.rep_dept:
                        continue
                    rows.append([
                        cp.accession_no,
                        bk.title,
                        st.full_name,
                        st.roll_number,
                        st.department,
                        as_utc(ln.issued_at).strftime("%d %b %Y"),
                        as_utc(ln.due_date).strftime("%d %b %Y"),
                        ln.status.value.title(),
                    ])
                return title, range_label, headers, rows, f"Total {self.report_type} loans: {len(rows)}"

            if self.report_type == "lost":
                title = "Lost & Misplaced Books Report"
                headers = ["Accession No.", "Book Title", "Responsible", "Department", "Reported", "Status", "Recovered"]
                recs = session.exec(select(LossRecord).order_by(desc(LossRecord.reported_at))).all()
                rows = []
                for rec in recs:
                    rd = as_utc(rec.reported_at).date()
                    if d_from and rd < d_from:
                        continue
                    if d_to and rd > d_to:
                        continue
                    cp = session.get(BookCopy, rec.copy_id)
                    bk = session.get(Book, cp.book_id) if cp else None
                    st = session.get(Student, rec.student_id) if rec.student_id else None
                    if self.rep_dept != "All" and (st is None or st.department != self.rep_dept):
                        continue
                    rows.append([
                        cp.accession_no if cp else "—",
                        bk.title if bk else "—",
                        f"{st.full_name} ({st.roll_number})" if st else "Shelf Inventory",
                        st.department if st else "—",
                        as_utc(rec.reported_at).strftime("%d %b %Y"),
                        rec.status.value.title(),
                        as_utc(rec.recovered_at).strftime("%d %b %Y") if rec.recovered_at else "—",
                    ])
                return title, range_label, headers, rows, f"Total lost/recovered entries: {len(rows)}"

            if self.report_type == "damaged":
                title = "Damaged Books Inventory Report"
                headers = ["Accession No.", "Book Title", "Category", "Condition", "Shelf", "Price (Rs.)", "Status"]
                copies = session.exec(select(BookCopy).where(BookCopy.status == CopyStatus.DAMAGED)).all()
                rows = []
                for cp in copies:
                    bk = session.get(Book, cp.book_id)
                    if not bk:
                        continue
                    rows.append([
                        cp.accession_no,
                        bk.title,
                        bk.category,
                        cp.condition.value.title(),
                        cp.shelf_override or bk.shelf_location,
                        f"{Decimal(bk.price):.2f}",
                        cp.status.value.title(),
                    ])
                return title, range_label, headers, rows, f"Total damaged physical copies: {len(rows)}"

            # Fines collection report
            title = "Fine Collection Report"
            headers = ["Receipt No.", "Student", "Roll No.", "Department", "Type", "Amount (Rs.)", "Status", "Issued", "Paid"]
            fines = session.exec(select(Fine).order_by(desc(Fine.issued_at))).all()
            rows = []
            paid_total = Decimal("0.00")
            unpaid_total = Decimal("0.00")
            waived_total = Decimal("0.00")
            for f in fines:
                fd = as_utc(f.issued_at).date()
                if d_from and fd < d_from:
                    continue
                if d_to and fd > d_to:
                    continue
                st = session.get(Student, f.student_id)
                if not st:
                    continue
                if self.rep_dept != "All" and st.department != self.rep_dept:
                    continue
                amt = Decimal(f.amount)
                if f.status == FineStatus.PAID:
                    paid_total += amt
                elif f.status == FineStatus.UNPAID:
                    unpaid_total += amt
                else:
                    waived_total += amt
                rows.append([
                    f.receipt_no,
                    st.full_name,
                    st.roll_number,
                    st.department,
                    f.fine_type.value.title(),
                    f"{amt:.2f}",
                    f.status.value.title(),
                    as_utc(f.issued_at).strftime("%d %b %Y"),
                    as_utc(f.paid_at).strftime("%d %b %Y") if f.paid_at else "—",
                ])
            summary = f"Paid: Rs. {paid_total:.2f} | Unpaid: Rs. {unpaid_total:.2f} | Waived: Rs. {waived_total:.2f}"
            return title, range_label, headers, rows, summary

    async def load_reports(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")
        _title, _rng, headers, rows, summary = self._build_report_data()
        self.report_headers = headers
        self.report_rows = rows
        self.report_summary = summary
        return None

    async def export_pdf(self):
        auth = await self.get_state(AuthState)
        with get_session() as session:
            require_admin(session, auth.session_token)
        title, range_label, headers, rows, summary = self._build_report_data()
        pdf_bytes = generate_report_pdf(
            report_title=title,
            date_range_label=range_label,
            headers=headers,
            rows=rows,
            summary_line=summary,
        )
        fname = f"PTUT_{self.report_type}_report_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf"
        return rx.download(data=pdf_bytes, filename=fname)

    async def export_excel(self):
        auth = await self.get_state(AuthState)
        with get_session() as session:
            require_admin(session, auth.session_token)
        title, range_label, headers, rows, summary = self._build_report_data()
        xlsx_bytes = generate_report_excel(
            report_title=title,
            date_range_label=range_label,
            headers=headers,
            rows=rows,
            summary_line=summary,
        )
        fname = f"PTUT_{self.report_type}_report_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx"
        return rx.download(data=xlsx_bytes, filename=fname)

    async def load_settings(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        if auth.user_role != UserRole.ADMIN.value:
            return rx.redirect("/my-library")
        self.clear_messages()
        with get_session() as session:
            cfg = ensure_default_settings(session)
            self.s_loan_period = str(cfg.loan_period_days)
            self.s_max_books = str(cfg.max_books_per_student)
            self.s_late_rate = f"{Decimal(cfg.late_fine_per_day):.2f}"
            self.s_damage_pct = f"{Decimal(cfg.damage_fine_pct_damaged):.2f}"
            self.s_torn_pct = f"{Decimal(cfg.damage_fine_pct_torn):.2f}"
            self.s_lost_charge = f"{Decimal(cfg.lost_processing_charge):.2f}"
            self.s_block_overdue = cfg.block_on_overdue
            self.s_block_unpaid = cfg.block_on_unpaid_fines
            self.s_updated_at = as_utc(cfg.updated_at).strftime("%d %b %Y · %H:%M UTC")
        return None

    def open_reset_dialog(self) -> None:
        self.clear_messages()
        self.show_reset_dialog = True

    def close_reset_dialog(self) -> None:
        self.show_reset_dialog = False

    async def confirm_reset_data(self):
        auth = await self.get_state(AuthState)
        self.show_reset_dialog = False
        try:
            with get_session() as session:
                require_admin(session, auth.session_token)
                reset_sample_data(session)
        except PermissionError as exc:
            self.error_msg = str(exc)
            return
        await self.load_settings()
        self.success_msg = "Sample PTUT dataset restored. Admin accounts were kept."

    async def save_settings(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            loan_days = int(self.s_loan_period.strip())
            max_books = int(self.s_max_books.strip())
            late_rate = Decimal(self.s_late_rate.strip())
            dmg_pct = Decimal(self.s_damage_pct.strip())
            torn_pct = Decimal(self.s_torn_pct.strip())
            lost_chg = Decimal(self.s_lost_charge.strip())
            if loan_days < 1 or max_books < 1 or late_rate < 0 or dmg_pct < 0 or torn_pct < 0 or lost_chg < 0:
                raise ValueError("All numeric values must be non-negative (loan days and max books >= 1).")
            if dmg_pct > 100 or torn_pct > 100:
                raise ValueError("Damage fine percentages cannot exceed 100%.")
        except (InvalidOperation, ValueError) as exc:
            self.error_msg = str(exc) or "Check that all numeric settings are valid."
            return

        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                cfg = ensure_default_settings(session)
                cfg.loan_period_days = loan_days
                cfg.max_books_per_student = max_books
                cfg.late_fine_per_day = late_rate
                cfg.damage_fine_pct_damaged = dmg_pct
                cfg.damage_fine_pct_torn = torn_pct
                cfg.lost_processing_charge = lost_chg
                cfg.block_on_overdue = self.s_block_overdue
                cfg.block_on_unpaid_fines = self.s_block_unpaid
                cfg.updated_at = datetime.now(timezone.utc)
                cfg.updated_by_user_id = admin.id
                session.add(cfg)
                log_activity(
                    session,
                    action=ActivityAction.SETTINGS_UPDATED,
                    actor_user_id=admin.id or 0,
                    summary=(
                        f"Updated lending rules: {loan_days}d loan, max {max_books} books, "
                        f"Rs. {late_rate:.2f}/day late fine, {dmg_pct:.0f}%/{torn_pct:.0f}% damage, "
                        f"Rs. {lost_chg:.2f} lost processing fee."
                    ),
                )
                session.commit()
                self.s_updated_at = as_utc(cfg.updated_at).strftime("%d %b %Y · %H:%M UTC")
                self.success_msg = "Library business rules saved and applied immediately to new transactions."
        except PermissionError as exc:
            self.error_msg = str(exc)
