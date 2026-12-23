"""Admin Dashboard and Student My Overview pages."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import (
    empty_state,
    kpi_card,
    page_header,
    status_text,
    table_header_cell,
)
from ptut_library.states.auth_state import AuthState
from ptut_library.states.dashboard_state import DashboardState


def _activity_row(item: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.text(item["action"], font_weight="600", font_size="13px", color=styles.TEXT_PRIMARY, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(item["summary"], font_size="13px", color=styles.TEXT_SECONDARY),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(item["dept"], font_size="12.5px", color=styles.TEXT_MUTED, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(item["time"], font_size="12px", color=styles.TEXT_MUTED, style=styles.MONO_NUM_STYLE, white_space="nowrap"),
            padding="10px 12px",
        ),
    )


def _stat_card(
    label: str,
    value: rx.Var[int],
    icon_name: str,
    icon_color: str,
    icon_bg: rx.Var[str],
) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.center(
                rx.icon(icon_name, size=24, color=icon_color),
                width="48px",
                height="48px",
                border_radius="10px",
                background=icon_bg,
            ),
            rx.text(
                value,
                font_family=styles.FONT_DISPLAY,
                font_size=rx.breakpoints(initial="32px", md="40px"),
                font_weight="600",
                color=styles.TEXT_PRIMARY,
                line_height="1.1",
                style=styles.MONO_NUM_STYLE,
            ),
            rx.text(
                label,
                font_size="14px",
                font_weight="500",
                color=styles.TEXT_SECONDARY,
                line_height="1.3",
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        padding=rx.breakpoints(initial="18px", md="24px"),
        background=styles.BG_SURFACE,
        border=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
        border_radius="12px",
        width="100%",
    )


def admin_dashboard_page() -> rx.Component:
    content = rx.vstack(
        page_header(
            "Library Dashboard",
            "Live overview of PTUT physical inventory, circulation, and unpaid fines.",
            rx.link(
                rx.button("Issue Book", style=styles.BTN_PRIMARY_STYLE),
                href="/issue",
            ),
            rx.link(
                rx.button("Process Return", style=styles.BTN_SECONDARY_STYLE),
                href="/returns",
            ),
        ),
        rx.box(
            rx.image(
                src="/ptut_campus.png",
                alt="Punjab Tianjin University of Technology campus building",
                width="100%",
                height="100%",
                object_fit="cover",
                object_position="center",
                position="absolute",
                inset="0",
            ),
            rx.box(
                position="absolute",
                inset="0",
                background="linear-gradient(to right, rgba(15, 23, 42, 0.82), rgba(15, 23, 42, 0.45), rgba(15, 23, 42, 0.15))",
            ),
            rx.vstack(
                rx.text(
                    "Punjab Tianjin University of Technology",
                    font_family=styles.FONT_DISPLAY,
                    font_size=rx.breakpoints(initial="18px", md="22px"),
                    font_weight="600",
                    color="#FFFFFF",
                    letter_spacing="-0.02em",
                ),
                rx.text(
                    "Central Library Operations · Lahore Campus",
                    font_size="13px",
                    color="#E2E8F0",
                ),
                spacing="1",
                align="start",
                position="relative",
                z_index="1",
                padding=rx.breakpoints(initial="20px", md="24px"),
                justify="end",
                height="100%",
            ),
            position="relative",
            width="100%",
            height=rx.breakpoints(initial="128px", md="156px"),
            border_radius="10px",
            overflow="hidden",
            border=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
        ),
        rx.grid(
            _stat_card(
                "Available Books",
                DashboardState.available_books,
                "book-open",
                rx.color_mode_cond(light="#047857", dark="#34D399"),
                rx.color_mode_cond(light="#ECFDF5", dark="#064E3B"),
            ),
            _stat_card(
                "Total Issued",
                DashboardState.total_issued,
                "book-up",
                rx.color_mode_cond(light="#1E3A8A", dark="#60A5FA"),
                rx.color_mode_cond(light="#EFF6FF", dark="#172554"),
            ),
            _stat_card(
                "Returned Books",
                DashboardState.returned_books,
                "book-check",
                rx.color_mode_cond(light="#0F766E", dark="#2DD4BF"),
                rx.color_mode_cond(light="#F0FDFA", dark="#134E4A"),
            ),
            _stat_card(
                "Pending Return",
                DashboardState.pending_return,
                "clock",
                rx.color_mode_cond(light="#B45309", dark="#FBBF24"),
                rx.color_mode_cond(light="#FFFBEB", dark="#451A03"),
            ),
            columns=rx.breakpoints(initial="2", lg="4"),
            spacing="4",
            width="100%",
        ),
        rx.grid(
            rx.box(
                rx.vstack(
                    rx.text("Inventory by Copy Status", font_size="14.5px", font_weight="600", color=styles.TEXT_PRIMARY),
                    rx.recharts.bar_chart(
                        rx.recharts.bar(data_key="count", fill="#1E3A8A", radius=[4, 4, 0, 0]),
                        rx.recharts.x_axis(data_key="status"),
                        rx.recharts.y_axis(),
                        rx.recharts.cartesian_grid(stroke_dasharray="3 3", opacity=0.25),
                        rx.recharts.tooltip(),
                        data=DashboardState.status_chart_data,
                        height=240,
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                style=styles.CARD_STYLE,
            ),
            rx.box(
                rx.vstack(
                    rx.text("Borrowing Activity by Department", font_size="14.5px", font_weight="600", color=styles.TEXT_PRIMARY),
                    rx.recharts.bar_chart(
                        rx.recharts.bar(data_key="loans", fill="#B45309", radius=[4, 4, 0, 0]),
                        rx.recharts.x_axis(data_key="department"),
                        rx.recharts.y_axis(),
                        rx.recharts.cartesian_grid(stroke_dasharray="3 3", opacity=0.25),
                        rx.recharts.tooltip(),
                        data=DashboardState.dept_chart_data,
                        height=240,
                        width="100%",
                    ),
                    spacing="3",
                    width="100%",
                ),
                style=styles.CARD_STYLE,
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        rx.vstack(
            rx.hstack(
                rx.text("Recent Library Activity", font_size="15px", font_weight="600", color=styles.TEXT_PRIMARY),
                rx.spacer(),
                rx.link(
                    rx.text("View full log", font_size="13px", color=styles.ACCENT_NAVY, font_weight="500"),
                    href="/activity",
                ),
                width="100%",
                align="center",
            ),
            rx.box(
                rx.cond(
                    DashboardState.recent_activity.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                table_header_cell("Action"),
                                table_header_cell("Summary"),
                                table_header_cell("Department"),
                                table_header_cell("Timestamp"),
                            )
                        ),
                        rx.table.body(rx.foreach(DashboardState.recent_activity, _activity_row)),
                        width="100%",
                        size="2",
                    ),
                    empty_state("No activity recorded yet."),
                ),
                style=styles.TABLE_WRAPPER_STYLE,
            ),
            spacing="3",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )
    return app_shell("Dashboard", content)


def _student_loan_row(item: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(item["title"], font_weight="600", font_size="13.5px", color=styles.TEXT_PRIMARY), padding="10px 12px"),
        rx.table.cell(rx.text(item["accession_no"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY), padding="10px 12px"),
        rx.table.cell(rx.text(item["issued_at"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY), padding="10px 12px"),
        rx.table.cell(rx.text(item["due_date"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_PRIMARY), padding="10px 12px"),
        rx.table.cell(rx.text(item["returned_at"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY), padding="10px 12px"),
        rx.table.cell(status_text(item["status"]), padding="10px 12px"),
    )


def student_overview_page() -> rx.Component:
    content = rx.vstack(
        page_header(
            "My Library Overview",
            "Track your issued books, upcoming due dates, borrowing history, and fines.",
            rx.link(
                rx.button("Search Catalogue", style=styles.BTN_PRIMARY_STYLE),
                href="/books",
            ),
        ),
        rx.grid(
            kpi_card("Roll Number", AuthState.student_roll, AuthState.student_dept),
            kpi_card("Currently Issued", DashboardState.my_active_count, "Active loans", tone="info"),
            kpi_card("Overdue Books", DashboardState.my_overdue_count, "Return immediately if > 0", tone="danger"),
            kpi_card("Unpaid Fines (Rs.)", DashboardState.my_unpaid_total, "Pay at library counter", tone="warn"),
            columns=rx.breakpoints(initial="1", sm="2", lg="4"),
            spacing="4",
            width="100%",
        ),
        rx.vstack(
            rx.text("Currently Issued Books", font_size="15px", font_weight="600", color=styles.TEXT_PRIMARY),
            rx.box(
                rx.cond(
                    DashboardState.my_active_loans.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                table_header_cell("Book Title"),
                                table_header_cell("Accession No."),
                                table_header_cell("Issued"),
                                table_header_cell("Due Date"),
                                table_header_cell("Returned"),
                                table_header_cell("Status"),
                            )
                        ),
                        rx.table.body(rx.foreach(DashboardState.my_active_loans, _student_loan_row)),
                        width="100%",
                        size="2",
                    ),
                    empty_state("You have no books currently issued.", "Visit the catalogue to check shelf availability."),
                ),
                style=styles.TABLE_WRAPPER_STYLE,
            ),
            spacing="3",
            width="100%",
        ),
        rx.vstack(
            rx.text("Borrowing History", font_size="15px", font_weight="600", color=styles.TEXT_PRIMARY),
            rx.box(
                rx.cond(
                    DashboardState.my_loan_history.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                table_header_cell("Book Title"),
                                table_header_cell("Accession No."),
                                table_header_cell("Issued"),
                                table_header_cell("Due Date"),
                                table_header_cell("Returned"),
                                table_header_cell("Status"),
                            )
                        ),
                        rx.table.body(rx.foreach(DashboardState.my_loan_history, _student_loan_row)),
                        width="100%",
                        size="2",
                    ),
                    empty_state("No past borrowing history yet."),
                ),
                style=styles.TABLE_WRAPPER_STYLE,
            ),
            spacing="3",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )
    return app_shell("My Library", content)
