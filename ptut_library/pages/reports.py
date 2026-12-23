"""Reports page exporting PDF (ReportLab) and Excel (openpyxl) reports (Admin only)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import empty_state, page_header, table_header_cell
from ptut_library.constants import DEPARTMENTS
from ptut_library.states.admin_state import AdminState


def _report_row(cells: list[str]) -> rx.Component:
    return rx.table.row(
        rx.foreach(
            cells,
            lambda c: rx.table.cell(
                rx.text(c, font_size="12.5px", color=styles.TEXT_PRIMARY, white_space="nowrap"),
                padding="9px 12px",
            ),
        )
    )


def reports_page() -> rx.Component:
    content = rx.vstack(
        page_header(
            "Reports & Exports",
            "Generate institutional reports and export directly to PDF (ReportLab) or Excel (openpyxl).",
            rx.button(rx.icon("file-text", size=15), "Export PDF", on_click=AdminState.export_pdf, style=styles.BTN_PRIMARY_STYLE),
            rx.button(rx.icon("file-spreadsheet", size=15), "Export Excel", on_click=AdminState.export_excel, style=styles.BTN_SECONDARY_STYLE),
        ),
        rx.flex(
            rx.select(
                ["issued", "overdue", "lost", "damaged", "fines"],
                value=AdminState.report_type,
                on_change=AdminState.set_report_type,
            ),
            rx.select(
                ["All", *DEPARTMENTS],
                value=AdminState.rep_dept,
                on_change=AdminState.set_rep_dept,
            ),
            rx.input(type="date", value=AdminState.rep_from, on_change=AdminState.set_rep_from, max_width="160px", style=styles.INPUT_STYLE),
            rx.input(type="date", value=AdminState.rep_to, on_change=AdminState.set_rep_to, max_width="160px", style=styles.INPUT_STYLE),
            rx.button("Preview Report", on_click=AdminState.load_reports, style=styles.BTN_SECONDARY_STYLE),
            wrap="wrap",
            gap="10px",
            align="center",
            width="100%",
        ),
        rx.cond(
            AdminState.report_summary != "",
            rx.text(
                AdminState.report_summary,
                font_size="13.5px",
                font_weight="600",
                color=styles.ACCENT_NAVY,
                style=styles.MONO_NUM_STYLE,
            ),
            rx.fragment(),
        ),
        rx.box(
            rx.cond(
                AdminState.report_rows.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.foreach(
                                AdminState.report_headers,
                                lambda h: table_header_cell(h),
                            )
                        )
                    ),
                    rx.table.body(rx.foreach(AdminState.report_rows, _report_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No rows match the selected report parameters.", "Adjust date range or department and click Preview Report."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        spacing="4",
        width="100%",
    )
    return app_shell("Reports", content)
