"""Issue Book, Return & Condition, and Lost/Recovery desk pages (Admin only)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import (
    empty_state,
    feedback_banner,
    field_group,
    page_header,
    status_text,
    table_header_cell,
)
from ptut_library.states.circulation_state import CirculationState


def issue_page() -> rx.Component:
    confirm_dialog = rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Confirm Book Issue"),
            rx.alert_dialog.description(
                "Issue '" + CirculationState.selected_copy_label + "' to '" + CirculationState.selected_student_label + "' for " + CirculationState.issue_loan_period_label + "?"
            ),
            rx.hstack(
                rx.spacer(),
                rx.button("Cancel", on_click=CirculationState.close_issue_confirm, style=styles.BTN_SECONDARY_STYLE),
                rx.button("Confirm Issue", on_click=CirculationState.confirm_issue_book, style=styles.BTN_PRIMARY_STYLE),
                spacing="2",
                margin_top="16px",
                width="100%",
            ),
        ),
        open=CirculationState.show_issue_confirm,
    )

    content = rx.vstack(
        page_header(
            "Issue Book Desk",
            "Live lending rule validation runs automatically before confirming any new issue.",
        ),
        feedback_banner(CirculationState.error_msg, CirculationState.success_msg, CirculationState.clear_messages),
        rx.box(
            rx.vstack(
                field_group(
                    "1. Select Student *",
                    rx.select(
                        CirculationState.student_options,
                        placeholder="Choose a registered student...",
                        value=CirculationState.selected_student_label,
                        on_change=CirculationState.set_selected_student,
                        width="100%",
                    ),
                ),
                rx.cond(
                    CirculationState.elig_checked,
                    rx.vstack(
                        rx.hstack(
                            rx.icon(
                                rx.cond(CirculationState.elig_ok, "circle-check", "circle-alert"),
                                size=17,
                                color=rx.cond(CirculationState.elig_ok, styles.COLOR_OK, styles.COLOR_DANGER),
                            ),
                            rx.text(
                                rx.cond(
                                    CirculationState.elig_ok,
                                    "Student is eligible to borrow.",
                                    "Student is blocked from borrowing.",
                                ),
                                font_weight="600",
                                font_size="13.5px",
                                color=rx.cond(CirculationState.elig_ok, styles.COLOR_OK, styles.COLOR_DANGER),
                            ),
                            spacing="2",
                            align="center",
                        ),
                        rx.text(CirculationState.elig_summary, font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY),
                        rx.foreach(
                            CirculationState.elig_reasons,
                            lambda r: rx.text("• " + r, font_size="13px", color=styles.COLOR_DANGER),
                        ),
                        padding="12px 14px",
                        border_radius="8px",
                        width="100%",
                        spacing="1",
                        align="start",
                        background=rx.cond(
                            CirculationState.elig_ok,
                            rx.color_mode_cond(light="#F0FDF4", dark="#052E16"),
                            rx.color_mode_cond(light="#FEF2F2", dark="#450A0A"),
                        ),
                        border=rx.cond(
                            CirculationState.elig_ok,
                            rx.color_mode_cond(light="1px solid #BBF7D0", dark="1px solid #14532D"),
                            rx.color_mode_cond(light="1px solid #FECACA", dark="1px solid #7F1D1D"),
                        ),
                    ),
                    rx.fragment(),
                ),
                field_group(
                    "2. Select Available Physical Copy *",
                    rx.select(
                        CirculationState.copy_options,
                        placeholder="Choose accession number & title...",
                        value=CirculationState.selected_copy_label,
                        on_change=CirculationState.set_selected_copy,
                        width="100%",
                    ),
                ),
                field_group(
                    "Desk Remarks (optional)",
                    rx.input(
                        placeholder="e.g., Issued with CD/appendix included",
                        value=CirculationState.issue_notes,
                        on_change=CirculationState.set_issue_notes,
                        style=styles.INPUT_STYLE,
                    ),
                ),
                rx.hstack(
                    rx.text("Loan duration: " + CirculationState.issue_loan_period_label, font_size="13px", color=styles.TEXT_MUTED),
                    rx.spacer(),
                    rx.button("Review & Issue Book", on_click=CirculationState.prompt_issue_confirm, style=styles.BTN_PRIMARY_STYLE),
                    width="100%",
                    align="center",
                ),
                spacing="4",
                width="100%",
            ),
            style=styles.CARD_STYLE,
            max_width="760px",
        ),
        confirm_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Issue Book", content)


def _active_loan_row(ln: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(ln["title"], font_weight="600", font_size="13.5px", color=styles.TEXT_PRIMARY),
                rx.text(ln["accession_no"], font_size="12px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(ln["student_name"], font_weight="500", font_size="13px", color=styles.TEXT_PRIMARY),
                rx.text(ln["roll_number"] + " · " + ln["dept_sec"], font_size="12px", color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(rx.text(ln["issued_at"], font_size="12px", style=styles.MONO_NUM_STYLE, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(rx.text(ln["issued_by"], font_size="12px", color=styles.TEXT_SECONDARY, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(rx.text(ln["due_date"], font_size="12px", style=styles.MONO_NUM_STYLE, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(status_text(ln["status"]), padding="10px 12px"),
        rx.table.cell(
            rx.button(
                "Return",
                size="1",
                style=styles.BTN_PRIMARY_STYLE,
                height="30px",
                on_click=lambda: CirculationState.open_return_dialog(ln["id"], ln["title"] + " (" + ln["accession_no"] + ")"),
            ),
            padding="10px 12px",
            text_align="right",
        ),
    )


def returns_page() -> rx.Component:
    return_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title("Process Book Return"),
                rx.text(CirculationState.return_target_label, font_size="13.5px", font_weight="600", color=styles.TEXT_PRIMARY),
                field_group(
                    "Returned Book Condition",
                    rx.select(
                        ["good", "damaged", "torn"],
                        value=CirculationState.return_condition,
                        on_change=CirculationState.set_return_condition,
                        width="100%",
                    ),
                ),
                rx.box(
                    rx.vstack(
                        rx.text("Automated Fine Preview", font_size="12.5px", font_weight="600", color=styles.TEXT_SECONDARY),
                        rx.hstack(
                            rx.text("Late fine (" + CirculationState.preview_late_days + " day(s))", font_size="13px"),
                            rx.spacer(),
                            rx.text("Rs. " + CirculationState.preview_late_amount, style=styles.MONO_NUM_STYLE, font_size="13px", font_weight="600"),
                            width="100%",
                        ),
                        rx.text(CirculationState.preview_late_detail, font_size="11.5px", color=styles.TEXT_MUTED),
                        rx.hstack(
                            rx.text("Damage fine", font_size="13px"),
                            rx.spacer(),
                            rx.text("Rs. " + CirculationState.preview_damage_amount, style=styles.MONO_NUM_STYLE, font_size="13px", font_weight="600"),
                            width="100%",
                        ),
                        rx.text(CirculationState.preview_damage_detail, font_size="11.5px", color=styles.TEXT_MUTED),
                        rx.divider(color=styles.BORDER_SUBTLE),
                        rx.hstack(
                            rx.text("Total Fine to Apply", font_size="13.5px", font_weight="700"),
                            rx.spacer(),
                            rx.text("Rs. " + CirculationState.preview_total_amount, style=styles.MONO_NUM_STYLE, font_size="15px", font_weight="700", color=styles.COLOR_DANGER),
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    padding="14px",
                    border_radius="8px",
                    background=styles.BG_SUBTLE,
                    width="100%",
                ),
                field_group(
                    "Return Notes (optional)",
                    rx.input(value=CirculationState.return_notes, on_change=CirculationState.set_return_notes, placeholder="Inspect binding, pages, cover...", style=styles.INPUT_STYLE),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=CirculationState.close_return_dialog, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Confirm Return", on_click=CirculationState.confirm_return_book, style=styles.BTN_PRIMARY_STYLE),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="500px",
        ),
        open=CirculationState.show_return_dialog,
    )

    content = rx.vstack(
        page_header(
            "Returns & Condition Check",
            "Select an active loan, record condition, and apply late/damage fines automatically.",
        ),
        feedback_banner(CirculationState.error_msg, CirculationState.success_msg, CirculationState.clear_messages),
        rx.hstack(
            rx.input(
                placeholder="Search student, roll no., book, or accession no...",
                value=CirculationState.return_search,
                on_change=CirculationState.set_return_search,
                max_width="400px",
                style=styles.INPUT_STYLE,
            ),
            rx.button("Filter", on_click=CirculationState.load_returns_desk, style=styles.BTN_SECONDARY_STYLE),
            spacing="2",
            width="100%",
        ),
        rx.box(
            rx.cond(
                CirculationState.active_loans.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Book / Accession"),
                            table_header_cell("Student"),
                            table_header_cell("Issued"),
                            table_header_cell("Issued By"),
                            table_header_cell("Due Date"),
                            table_header_cell("Status"),
                            table_header_cell("Action", align="right"),
                        )
                    ),
                    rx.table.body(rx.foreach(CirculationState.active_loans, _active_loan_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No active issued loans right now."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        return_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Returns", content)


def _loss_row(rec: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(rec["title"], font_weight="600", font_size="13.5px"),
                rx.text(rec["accession_no"], font_size="12px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(rx.text(rec["student"], font_size="13px"), padding="10px 12px"),
        rx.table.cell(rx.text(rec["reason"], font_size="12.5px", color=styles.TEXT_SECONDARY), padding="10px 12px"),
        rx.table.cell(rx.text(rec["reported_at"], font_size="12px", style=styles.MONO_NUM_STYLE, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(status_text(rec["status"]), padding="10px 12px"),
        rx.table.cell(rx.text(rec["recovered_at"], font_size="12px", style=styles.MONO_NUM_STYLE, white_space="nowrap"), padding="10px 12px"),
        rx.table.cell(
            rx.cond(
                rec["status"] == "lost",
                rx.button(
                    "Recover Copy",
                    size="1",
                    variant="outline",
                    cursor="pointer",
                    on_click=lambda: CirculationState.open_recover_dialog(rec["id"], rec["accession_no"]),
                ),
                rx.text("Recovered (" + rec["recovered_condition"] + ")", font_size="12px", color=styles.COLOR_OK),
            ),
            padding="10px 12px",
            text_align="right",
        ),
    )


def lost_page() -> rx.Component:
    report_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title("Report Book as Lost / Misplaced"),
                rx.text(
                    "If the copy is currently issued to a student, a replacement fine (book price + processing charge) is applied automatically.",
                    font_size="13px",
                    color=styles.TEXT_SECONDARY,
                ),
                field_group(
                    "Select Copy *",
                    rx.select(
                        CirculationState.report_lost_copy_options,
                        placeholder="Choose accession copy...",
                        value=CirculationState.lost_copy_label,
                        on_change=CirculationState.set_lost_copy_label,
                        width="100%",
                    ),
                ),
                field_group(
                    "Reason / Details *",
                    rx.text_area(placeholder="Explain how/when the copy was reported lost...", value=CirculationState.lost_reason, on_change=CirculationState.set_lost_reason, width="100%"),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=CirculationState.close_report_lost_dialog, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Mark Lost & Apply Fine", on_click=CirculationState.confirm_report_lost, style=styles.BTN_DANGER_STYLE),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="540px",
        ),
        open=CirculationState.show_report_lost_dialog,
    )

    recover_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title("Recover Lost Copy — " + CirculationState.recover_target_label),
                field_group(
                    "Condition Found",
                    rx.select(["good", "damaged", "torn"], value=CirculationState.recover_condition, on_change=CirculationState.set_recover_condition, width="100%"),
                ),
                rx.checkbox(
                    "Automatically waive any unpaid replacement fine for this loss record",
                    checked=CirculationState.recover_waive_fine,
                    on_change=CirculationState.set_recover_waive_fine,
                ),
                field_group(
                    "Recovery Notes",
                    rx.input(value=CirculationState.recover_notes, on_change=CirculationState.set_recover_notes, placeholder="Found in lab/hostel/returned later...", style=styles.INPUT_STYLE),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=CirculationState.close_recover_dialog, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Confirm Recovery", on_click=CirculationState.confirm_recover_copy, style=styles.BTN_PRIMARY_STYLE),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="500px",
        ),
        open=CirculationState.show_recover_dialog,
    )

    content = rx.vstack(
        page_header(
            "Lost & Misplaced Books",
            "Track lost copies, automatic replacement fines, and recover books found later.",
            rx.button(rx.icon("triangle-alert", size=15), "Report Lost Copy", on_click=CirculationState.open_report_lost, style=styles.BTN_DANGER_STYLE),
        ),
        feedback_banner(CirculationState.error_msg, CirculationState.success_msg, CirculationState.clear_messages),
        rx.box(
            rx.cond(
                CirculationState.loss_records.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Book / Accession"),
                            table_header_cell("Responsible"),
                            table_header_cell("Reason"),
                            table_header_cell("Reported"),
                            table_header_cell("Status"),
                            table_header_cell("Recovered"),
                            table_header_cell("Action", align="right"),
                        )
                    ),
                    rx.table.body(rx.foreach(CirculationState.loss_records, _loss_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No lost or misplaced books recorded."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        report_dialog,
        recover_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Lost & Recovery", content)
