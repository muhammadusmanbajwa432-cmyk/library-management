"""On-screen fine receipt with print and PDF download buttons."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.services.report_service import UNIVERSITY_NAME
from ptut_library.states.fines_state import FinesState

RECEIPT_ID = "fine-receipt"

# While printing, hide the rest of the app so only the receipt reaches the paper.
PRINT_CSS = f"""
@media print {{
  body * {{ visibility: hidden; }}
  #{RECEIPT_ID}, #{RECEIPT_ID} * {{ visibility: visible; color: black; }}
  #{RECEIPT_ID} {{ position: fixed; inset: 0; padding: 24px; background: white; }}
}}
"""


def _row(label: str, value: rx.Var | str) -> rx.Component:
    return rx.flex(
        rx.text(label, font_size="13px", color=styles.TEXT_SECONDARY, white_space="nowrap"),
        rx.text(value, font_size="13px", font_weight="600", color=styles.TEXT_PRIMARY, text_align="right"),
        justify="between",
        gap="16px",
        width="100%",
    )


def _signature(label: str) -> rx.Component:
    return rx.text(
        label,
        font_size="12px",
        color=styles.TEXT_SECONDARY,
        text_align="center",
        border_top="1px solid #94A3B8",
        padding_top="6px",
        width="45%",
    )


def _receipt_body() -> rx.Component:
    receipt = FinesState.receipt
    return rx.vstack(
        rx.vstack(
            rx.text(UNIVERSITY_NAME, font_size="17px", font_weight="700", color=styles.ACCENT_NAVY),
            rx.text(
                "Central Library Official Fine Receipt",
                font_size="12px",
                color=styles.TEXT_SECONDARY,
            ),
            spacing="1",
        ),
        rx.divider(),
        _row("Receipt No.", receipt["receipt_no"]),
        _row("Status", receipt["status"].upper()),
        _row("Issued Date", receipt["issued_at"]),
        _row("Payment Date", rx.cond(receipt["paid_at"] == "", "—", receipt["paid_at"])),
        rx.divider(),
        _row("Student", receipt["student_name"] + " (" + receipt["roll_number"] + ")"),
        _row("Department / Section", receipt["department"] + " · Sec " + receipt["section"]),
        _row("Book / Accession", receipt["book_title"] + " (" + receipt["accession_no"] + ")"),
        _row("Fine Type", receipt["fine_type"].capitalize()),
        _row("Breakdown", receipt["calculation_detail"]),
        rx.cond(
            receipt["waive_reason"] != "",
            _row("Waiver Reason", receipt["waive_reason"]),
            rx.fragment(),
        ),
        rx.divider(),
        rx.flex(
            rx.text("Total Fine Amount", font_size="14px", font_weight="600"),
            rx.text("Rs. " + receipt["amount"], font_size="20px", font_weight="700", color=styles.ACCENT_NAVY),
            justify="between",
            align="center",
            width="100%",
        ),
        rx.flex(
            _signature("Student Signature"),
            _signature("Librarian / Cashier Signature"),
            justify="between",
            width="100%",
            padding_top="48px",
        ),
        id=RECEIPT_ID,
        spacing="3",
        width="100%",
    )


def receipt_dialog() -> rx.Component:
    """Receipt pop-up for the fine selected on the Fines page."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.el.style(PRINT_CSS),
            rx.dialog.title("Fine Receipt"),
            _receipt_body(),
            rx.hstack(
                rx.spacer(),
                rx.button(
                    "Close",
                    on_click=FinesState.set_show_receipt_dialog(False),
                    style=styles.BTN_SECONDARY_STYLE,
                ),
                rx.button(
                    rx.icon("printer", size=15),
                    "Print Receipt",
                    on_click=rx.call_script("window.print()"),
                    style=styles.BTN_SECONDARY_STYLE,
                ),
                rx.button(
                    rx.icon("file-down", size=15),
                    "Download PDF",
                    on_click=FinesState.download_receipt_pdf,
                    style=styles.BTN_PRIMARY_STYLE,
                ),
                spacing="2",
                margin_top="20px",
                width="100%",
            ),
            max_width="600px",
        ),
        open=FinesState.show_receipt_dialog,
        on_open_change=FinesState.set_show_receipt_dialog,
    )
