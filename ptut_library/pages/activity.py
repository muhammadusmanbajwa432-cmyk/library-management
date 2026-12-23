"""Append-only Activity Log viewer page (Admin only)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import empty_state, page_header, table_header_cell
from ptut_library.constants import DEPARTMENTS, SECTIONS
from ptut_library.models import ActivityAction
from ptut_library.states.admin_state import AdminState

_ACTION_OPTIONS = ["All", *[a.value for a in ActivityAction]]


def _log_row(row: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(row["time"], font_size="12px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_MUTED, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(rx.text(row["action"], font_size="12.5px", font_weight="600", color=styles.TEXT_PRIMARY, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(rx.text(row["student"], font_size="12.5px", color=styles.TEXT_SECONDARY, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(rx.text(row["dept_sec"], font_size="12px", color=styles.TEXT_MUTED, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(rx.text(row["summary"], font_size="13px", color=styles.TEXT_PRIMARY), padding="9px 12px"),
        rx.table.cell(rx.text(row["actor"], font_size="12px", color=styles.TEXT_MUTED, white_space="nowrap"), padding="9px 12px"),
    )


def activity_page() -> rx.Component:
    content = rx.vstack(
        page_header(
            "Activity Log",
            "Immutable audit trail of every book issued, returned, damaged, lost, recovered, and fine update.",
        ),
        rx.flex(
            rx.input(placeholder="Search student, roll no., accession, summary...", value=AdminState.act_search, on_change=AdminState.set_act_search, max_width="300px", style=styles.INPUT_STYLE),
            rx.select(["All", *DEPARTMENTS], value=AdminState.act_dept, on_change=AdminState.set_act_dept),
            rx.select(["All", *SECTIONS], value=AdminState.act_section, on_change=AdminState.set_act_section),
            rx.select(_ACTION_OPTIONS, value=AdminState.act_action, on_change=AdminState.set_act_action),
            rx.input(type="date", value=AdminState.act_from, on_change=AdminState.set_act_from, max_width="160px", style=styles.INPUT_STYLE),
            rx.input(type="date", value=AdminState.act_to, on_change=AdminState.set_act_to, max_width="160px", style=styles.INPUT_STYLE),
            rx.button("Filter", on_click=AdminState.load_activity, style=styles.BTN_PRIMARY_STYLE),
            wrap="wrap",
            gap="8px",
            align="center",
            width="100%",
        ),
        rx.box(
            rx.cond(
                AdminState.activity_rows.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Timestamp"),
                            table_header_cell("Action"),
                            table_header_cell("Student"),
                            table_header_cell("Dept / Sec"),
                            table_header_cell("Details"),
                            table_header_cell("By"),
                        )
                    ),
                    rx.table.body(rx.foreach(AdminState.activity_rows, _log_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No activity logs match the selected filters."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        spacing="4",
        width="100%",
    )
    return app_shell("Activity Log", content)
