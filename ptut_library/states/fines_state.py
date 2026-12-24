"""Fines ledger, payment, waiver, and ReportLab PDF receipt state."""

from __future__ import annotations

from decimal import Decimal

import reflex as rx
from sqlmodel import desc, select

from ptut_library.database import get_session
from ptut_library.models import (
    Fine,
    FineStatus,
    FineType,
    Student,
    UserRole,
)
from ptut_library.services.auth_service import (
    get_student_for_user,
    get_user_by_token,
    require_admin,
    require_authenticated,
)
from ptut_library.services.fine_service import (
    as_utc,
    get_receipt_details,
    mark_fine_paid,
    waive_fine,
)
from ptut_library.services.report_service import generate_fine_receipt_pdf
from ptut_library.states.auth_state import AuthState


class FinesState(rx.State):
    """Role-scoped fines view: Admin sees all; Students see strictly own fines."""

    fines: list[dict[str, str]] = []
    type_filter: str = "All"
    status_filter: str = "All"
    search_query: str = ""

    total_unpaid: str = "0.00"
    total_paid: str = "0.00"
    total_waived: str = "0.00"

    # Pay confirm dialog
    pay_target_id: int = 0
    pay_target_label: str = ""
    show_pay_dialog: bool = False

    # Waive dialog
    waive_target_id: int = 0
    waive_target_label: str = ""
    waive_reason: str = ""
    show_waive_dialog: bool = False

    # On-screen receipt
    receipt: dict[str, str] = {}
    receipt_fine_id: int = 0
    show_receipt_dialog: bool = False

    error_msg: str = ""
    success_msg: str = ""

    def clear_messages(self) -> None:
        self.error_msg = ""
        self.success_msg = ""

    def set_type_filter(self, v: str) -> None: self.type_filter = v
    def set_status_filter(self, v: str) -> None: self.status_filter = v
    def set_search_query(self, v: str) -> None: self.search_query = v
    def set_waive_reason(self, v: str) -> None: self.waive_reason = v

    def close_pay_dialog(self) -> None: self.show_pay_dialog = False
    def close_waive_dialog(self) -> None: self.show_waive_dialog = False
    def set_show_receipt_dialog(self, is_open: bool) -> None: self.show_receipt_dialog = is_open

    async def load_fines(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")

        with get_session() as session:
            user = get_user_by_token(session, auth.session_token)
            if user is None:
                return rx.redirect("/login")

            stmt = select(Fine).order_by(desc(Fine.issued_at))
            if user.role == UserRole.STUDENT:
                student = get_student_for_user(session, user)
                if student is None:
                    self.fines = []
                    return None
                stmt = stmt.where(Fine.student_id == student.id)

            if self.type_filter != "All":
                stmt = stmt.where(Fine.fine_type == FineType(self.type_filter))
            if self.status_filter != "All":
                stmt = stmt.where(Fine.status == FineStatus(self.status_filter))

            all_fines = session.exec(stmt).all()
            q = self.search_query.strip().lower()
            rows: list[dict[str, str]] = []
            unpaid_s = Decimal("0.00")
            paid_s = Decimal("0.00")
            waived_s = Decimal("0.00")
            for f in all_fines:
                st = session.get(Student, f.student_id)
                if st is None:
                    continue
                if q and not (
                    q in f.receipt_no.lower()
                    or q in st.full_name.lower()
                    or q in st.roll_number.lower()
                ):
                    continue
                amt = Decimal(f.amount)
                if f.status == FineStatus.UNPAID:
                    unpaid_s += amt
                elif f.status == FineStatus.PAID:
                    paid_s += amt
                else:
                    waived_s += amt

                rows.append(
                    {
                        "id": str(f.id or 0),
                        "receipt_no": f.receipt_no,
                        "student_name": st.full_name,
                        "roll_number": st.roll_number,
                        "dept_sec": f"{st.department} · Sec {st.section}",
                        "fine_type": f.fine_type.value,
                        "amount": f"{amt:.2f}",
                        "detail": f.calculation_detail,
                        "status": f.status.value,
                        "issued_at": as_utc(f.issued_at).strftime("%d %b %Y"),
                        "paid_at": as_utc(f.paid_at).strftime("%d %b %Y") if f.paid_at else "—",
                        "waive_reason": f.waive_reason or "",
                    }
                )
            self.fines = rows
            self.total_unpaid = f"{unpaid_s:.2f}"
            self.total_paid = f"{paid_s:.2f}"
            self.total_waived = f"{waived_s:.2f}"
        return None

    def open_pay_dialog(self, fine_id_str: str, label: str) -> None:
        self.clear_messages()
        self.pay_target_id = int(fine_id_str)
        self.pay_target_label = label
        self.show_pay_dialog = True

    async def confirm_pay_fine(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                fine = mark_fine_paid(session, self.pay_target_id, admin.id or 0)
                self.success_msg = f"Payment recorded for {fine.receipt_no} (Rs. {Decimal(fine.amount):.2f})."
            self.show_pay_dialog = False
            await self.load_fines()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            self.show_pay_dialog = False

    def open_waive_dialog(self, fine_id_str: str, label: str) -> None:
        self.clear_messages()
        self.waive_target_id = int(fine_id_str)
        self.waive_target_label = label
        self.waive_reason = ""
        self.show_waive_dialog = True

    async def confirm_waive_fine(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                fine = waive_fine(session, self.waive_target_id, self.waive_reason, admin.id or 0)
                self.success_msg = f"Waived fine {fine.receipt_no}."
            self.show_waive_dialog = False
            await self.load_fines()
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)

    async def _receipt_details(self, fine_id: int) -> dict[str, str]:
        """Load one receipt, checking that the signed-in user may see it."""
        auth = await self.get_state(AuthState)
        with get_session() as session:
            user = require_authenticated(session, auth.session_token)
            fine = session.get(Fine, fine_id)
            if fine is None:
                raise ValueError("Fine receipt not found.")
            if user.role == UserRole.STUDENT:
                own_record = get_student_for_user(session, user)
                if own_record is None or own_record.id != fine.student_id:
                    raise PermissionError("You can only view receipts for your own fines.")
            return get_receipt_details(session, fine)

    async def open_receipt(self, fine_id_str: str):
        """Show the receipt on screen, ready to print or download."""
        self.clear_messages()
        try:
            self.receipt = await self._receipt_details(int(fine_id_str))
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            return
        self.receipt_fine_id = int(fine_id_str)
        self.show_receipt_dialog = True

    async def download_receipt_pdf(self):
        """Download the open receipt as a ReportLab PDF."""
        try:
            details = await self._receipt_details(self.receipt_fine_id)
        except (PermissionError, ValueError) as exc:
            self.error_msg = str(exc)
            self.show_receipt_dialog = False
            return None
        pdf_bytes = generate_fine_receipt_pdf(**details)
        return rx.download(data=pdf_bytes, filename=f"{details['receipt_no']}.pdf")
