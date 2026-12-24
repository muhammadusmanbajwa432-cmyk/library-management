"""Fines ledger, payment/waiver dialogs, and receipts page."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.receipt import receipt_dialog
from ptut_library.components.ui import (
    empty_state,
    feedback_banner,
    field_group,
    kpi_card,
    page_header,
    status_text,
    table_header_cell,
)
from ptut_library.states.auth_state import AuthState
from ptut_library.states.fines_state import FinesState


def _fine_row(f: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(f["receipt_no"], font_size="12.5px", font_weight="600", style=styles.MONO_NUM_STYLE, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(f["student_name"], font_size="13px", font_weight="600", color=styles.TEXT_PRIMARY),
                rx.text(f["roll_number"] + " · " + f["dept_sec"], font_size="12px", color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(f["fine_type"], font_size="12.5px", text_transform="capitalize", font_weight="500"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.vstack(
                rx.text("Rs. " + f["amount"], font_size="13px", font_weight="700", style=styles.MONO_NUM_STYLE),
                rx.text(f["detail"], font_size="11.5px", color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(status_text(f["status"]), padding="10px 12px"),
        rx.table.cell(rx.text(f["paid_at"], font_size="12px", style=styles.MONO_NUM_STYLE, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    rx.icon("receipt", size=13),
                    "Receipt",
                    size="1",
                    variant="outline",
                    cursor="pointer",
                    on_click=lambda: FinesState.open_receipt(f["id"]),
                ),
                rx.cond(
                    AuthState.is_admin & (f["status"] == "unpaid"),
                    rx.hstack(
                        rx.button(
                            "Mark Paid",
                            size="1",
                            style=styles.BTN_PRIMARY_STYLE,
                            height="28px",
                            on_click=lambda: FinesState.open_pay_dialog(f["id"], f["receipt_no"] + " (Rs. " + f["amount"] + ")"),
                        ),
                        rx.button(
                            "Waive",
                            size="1",
                            variant="ghost",
                            color=styles.COLOR_WARN,
                            cursor="pointer",
                            on_click=lambda: FinesState.open_waive_dialog(f["id"], f["receipt_no"] + " (Rs. " + f["amount"] + ")"),
                        ),
                        spacing="1",
                    ),
                    rx.fragment(),
                ),
                spacing="1",
                justify="end",
            ),
            padding="10px 12px",
        ),
    )


def fines_page() -> rx.Component:
    pay_dialog = rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Confirm Fine Payment"),
            rx.alert_dialog.description(
                "Mark " + FinesState.pay_target_label + " as PAID and record today's payment timestamp?"
            ),
            rx.hstack(
                rx.spacer(),
                rx.button("Cancel", on_click=FinesState.close_pay_dialog, style=styles.BTN_SECONDARY_STYLE),
                rx.button("Confirm Payment", on_click=FinesState.confirm_pay_fine, style=styles.BTN_PRIMARY_STYLE),
                spacing="2",
                margin_top="16px",
                width="100%",
            ),
        ),
        open=FinesState.show_pay_dialog,
    )

    waive_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title("Waive Fine — " + FinesState.waive_target_label),
                field_group(
                    "Administrative Reason *",
                    rx.text_area(
                        placeholder="e.g., Approved medical leave / librarian override...",
                        value=FinesState.waive_reason,
                        on_change=FinesState.set_waive_reason,
                        width="100%",
                    ),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=FinesState.close_waive_dialog, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Confirm Waive", on_click=FinesState.confirm_waive_fine, style=styles.BTN_DANGER_STYLE),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="480px",
        ),
        open=FinesState.show_waive_dialog,
    )

    content = rx.vstack(
        page_header(
            "Fines & Receipts",
            "Separate late, damage, and loss fines with printable receipts and PDF downloads.",
        ),
        feedback_banner(FinesState.error_msg, FinesState.success_msg, FinesState.clear_messages),
        rx.grid(
            kpi_card("Unpaid Total (Rs.)", FinesState.total_unpaid, "Pending clearance", tone="danger"),
            kpi_card("Paid Total (Rs.)", FinesState.total_paid, "Collected revenue", tone="ok"),
            kpi_card("Waived Total (Rs.)", FinesState.total_waived, "Authorized exemptions"),
            columns=rx.breakpoints(initial="1", sm="3"),
            spacing="4",
            width="100%",
        ),
        rx.flex(
            rx.input(
                placeholder="Search receipt no., student, roll no...",
                value=FinesState.search_query,
                on_change=FinesState.set_search_query,
                max_width="320px",
                style=styles.INPUT_STYLE,
            ),
            rx.select(["All", "late", "damage", "lost"], value=FinesState.type_filter, on_change=FinesState.set_type_filter),
            rx.select(["All", "unpaid", "paid", "waived"], value=FinesState.status_filter, on_change=FinesState.set_status_filter),
            rx.button("Apply", on_click=FinesState.load_fines, style=styles.BTN_SECONDARY_STYLE),
            wrap="wrap",
            gap="10px",
            align="center",
            width="100%",
        ),
        rx.box(
            rx.cond(
                FinesState.fines.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Receipt No."),
                            table_header_cell("Student"),
                            table_header_cell("Type"),
                            table_header_cell("Amount & Formula"),
                            table_header_cell("Status"),
                            table_header_cell("Paid Date"),
                            table_header_cell("Actions", align="right"),
                        )
                    ),
                    rx.table.body(rx.foreach(FinesState.fines, _fine_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No fines found matching your filters."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        pay_dialog,
        waive_dialog,
        receipt_dialog(),
        spacing="4",
        width="100%",
    )
    return app_shell("Fines & Receipts", content)
