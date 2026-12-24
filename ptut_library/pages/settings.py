"""Editable library business rules settings page (Admin only)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import feedback_banner, field_group, page_header
from ptut_library.states.admin_state import AdminState


def settings_page() -> rx.Component:
    reset_dialog = rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Reset Sample PTUT Data"),
            rx.alert_dialog.description(
                "Delete all current books, students, loans, fines, and logs, and restore the original sample data? Library rules return to their defaults. This cannot be undone."
            ),
            rx.hstack(
                rx.spacer(),
                rx.button("Cancel", on_click=AdminState.close_reset_dialog, style=styles.BTN_SECONDARY_STYLE),
                rx.button("Reset Data", on_click=AdminState.confirm_reset_data, style=styles.BTN_DANGER_STYLE),
                spacing="2",
                margin_top="16px",
                width="100%",
            ),
        ),
        open=AdminState.show_reset_dialog,
    )

    content = rx.vstack(
        page_header(
            "Library Rules & Settings",
            "Changes apply immediately to new issues, returns, damage checks, and lost-book fines.",
            rx.button(
                rx.icon("rotate-ccw", size=15),
                "Reset Demo Data",
                on_click=AdminState.open_reset_dialog,
                style=styles.BTN_SECONDARY_STYLE,
            ),
        ),
        feedback_banner(AdminState.error_msg, AdminState.success_msg, AdminState.clear_messages),
        rx.box(
            rx.vstack(
                rx.grid(
                    field_group(
                        "Loan Period (days)",
                        rx.input(value=AdminState.s_loan_period, on_change=AdminState.set_s_loan_period, style=styles.INPUT_STYLE),
                    ),
                    field_group(
                        "Max Books per Student",
                        rx.input(value=AdminState.s_max_books, on_change=AdminState.set_s_max_books, style=styles.INPUT_STYLE),
                    ),
                    field_group(
                        "Late Fine (Rs. per day)",
                        rx.input(value=AdminState.s_late_rate, on_change=AdminState.set_s_late_rate, style=styles.INPUT_STYLE),
                    ),
                    field_group(
                        "Lost Book Processing Charge (Rs.)",
                        rx.input(value=AdminState.s_lost_charge, on_change=AdminState.set_s_lost_charge, style=styles.INPUT_STYLE),
                    ),
                    field_group(
                        "Damage Fine — 'damaged' (% of book price)",
                        rx.input(value=AdminState.s_damage_pct, on_change=AdminState.set_s_damage_pct, style=styles.INPUT_STYLE),
                    ),
                    field_group(
                        "Damage Fine — 'torn' (% of book price)",
                        rx.input(value=AdminState.s_torn_pct, on_change=AdminState.set_s_torn_pct, style=styles.INPUT_STYLE),
                    ),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="4",
                    width="100%",
                ),
                rx.divider(color=styles.BORDER_SUBTLE),
                rx.vstack(
                    rx.checkbox(
                        "Block new issue if student has overdue books",
                        checked=AdminState.s_block_overdue,
                        on_change=AdminState.set_s_block_overdue,
                    ),
                    rx.checkbox(
                        "Block new issue if student has unpaid fines",
                        checked=AdminState.s_block_unpaid,
                        on_change=AdminState.set_s_block_unpaid,
                    ),
                    spacing="2",
                    align="start",
                    width="100%",
                ),
                rx.hstack(
                    rx.text("Last updated: " + AdminState.s_updated_at, font_size="12px", color=styles.TEXT_MUTED, style=styles.MONO_NUM_STYLE),
                    rx.spacer(),
                    rx.button("Save Settings", on_click=AdminState.save_settings, style=styles.BTN_PRIMARY_STYLE),
                    width="100%",
                    align="center",
                ),
                spacing="4",
                width="100%",
            ),
            style=styles.CARD_STYLE,
            max_width="760px",
        ),
        reset_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Settings", content)
