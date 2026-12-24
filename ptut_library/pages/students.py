"""Students directory and full borrowing/fine profile pages (Admin only)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.layout import app_shell
from ptut_library.components.ui import (
    empty_state,
    feedback_banner,
    field_group,
    kpi_card,
    page_header,
    status_text,
    table_header_cell,
)
from ptut_library.constants import DEPARTMENTS, SECTIONS, SEMESTERS
from ptut_library.states.students_state import StudentsState


def _student_row(st: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.link(
                rx.text(st["roll_number"], font_size="12.5px", font_weight="600", style=styles.MONO_NUM_STYLE, color=styles.ACCENT_NAVY),
                href="/students/" + st["id"],
            ),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.vstack(
                rx.text(st["full_name"], font_weight="600", font_size="13.5px", color=styles.TEXT_PRIMARY),
                rx.text(st["email"] + " · " + st["phone"], font_size="12px", color=styles.TEXT_MUTED),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(rx.text(st["department"], font_size="12.5px", color=styles.TEXT_SECONDARY), padding="10px 12px"),
        rx.table.cell(
            rx.text(st["semester_label"] + " · Sec " + st["section"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(st["active_books"], font_size="13px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_PRIMARY),
            padding="10px 12px",
            text_align="right",
        ),
        rx.table.cell(
            rx.text(
                "Rs. " + st["unpaid_fines"],
                font_size="12.5px",
                style=styles.MONO_NUM_STYLE,
                color=rx.cond(st["unpaid_fines"] == "0.00", styles.TEXT_MUTED, styles.COLOR_DANGER),
                font_weight="600",
                white_space="nowrap",
            ),
            padding="10px 12px",
            text_align="right",
        ),
        rx.table.cell(
            rx.hstack(
                rx.link(rx.button("Profile", size="1", variant="outline", cursor="pointer"), href="/students/" + st["id"]),
                rx.button("Edit", size="1", variant="ghost", cursor="pointer", on_click=lambda: StudentsState.open_edit_student(st["id"])),
                rx.button(
                    "Archive",
                    size="1",
                    variant="ghost",
                    color=styles.COLOR_DANGER,
                    cursor="pointer",
                    on_click=lambda: StudentsState.prompt_archive_student(st["id"], st["full_name"]),
                ),
                spacing="1",
                justify="end",
            ),
            padding="10px 12px",
        ),
    )


def students_page() -> rx.Component:
    form_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title(rx.cond(StudentsState.editing_student_id == 0, "Register Student", "Edit Student Profile")),
                rx.grid(
                    field_group("Roll Number *", rx.input(placeholder="PTUT-SET-24-050", value=StudentsState.f_roll, on_change=StudentsState.set_f_roll, style=styles.INPUT_STYLE)),
                    field_group("Full Name *", rx.input(value=StudentsState.f_name, on_change=StudentsState.set_f_name, style=styles.INPUT_STYLE)),
                    field_group("Department", rx.select(DEPARTMENTS, value=StudentsState.f_dept, on_change=StudentsState.set_f_dept, width="100%")),
                    field_group("Semester (Optional)", rx.select(["Not set", *SEMESTERS], value=StudentsState.f_semester, on_change=StudentsState.set_f_semester, width="100%")),
                    field_group("Section", rx.select(SECTIONS, value=StudentsState.f_section, on_change=StudentsState.set_f_section, width="100%")),
                    field_group("Phone (Optional)", rx.input(placeholder="0300-0000000", value=StudentsState.f_phone, on_change=StudentsState.set_f_phone, style=styles.INPUT_STYLE)),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                ),
                field_group("University Email (Optional)", rx.input(placeholder="name@ptut.edu.pk", value=StudentsState.f_email, on_change=StudentsState.set_f_email, style=styles.INPUT_STYLE)),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=StudentsState.close_student_form, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Save Student", on_click=StudentsState.save_student, style=styles.BTN_PRIMARY_STYLE),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="600px",
        ),
        open=StudentsState.show_student_form,
    )

    archive_dialog = rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Archive Student"),
            rx.alert_dialog.description(
                "Archive " + StudentsState.archive_target_name + "? They will be hidden from the directory and new issues, but their borrowing and fine history is kept."
            ),
            rx.hstack(
                rx.spacer(),
                rx.button("Cancel", on_click=StudentsState.close_archive_dialog, style=styles.BTN_SECONDARY_STYLE),
                rx.button("Confirm Archive", on_click=StudentsState.confirm_archive_student, style=styles.BTN_DANGER_STYLE),
                spacing="2",
                margin_top="16px",
                width="100%",
            ),
        ),
        open=StudentsState.show_archive_dialog,
    )

    content = rx.vstack(
        page_header(
            "Students Directory",
            "Filter by name, roll number, department, semester, or section.",
            rx.button(rx.icon("user-plus", size=15), "Add Student", on_click=StudentsState.open_add_student, style=styles.BTN_PRIMARY_STYLE),
        ),
        feedback_banner(StudentsState.error_msg, StudentsState.success_msg, StudentsState.clear_messages),
        rx.flex(
            rx.input(placeholder="Search name, roll number, email...", value=StudentsState.search_query, on_change=StudentsState.set_search_query, max_width="320px", style=styles.INPUT_STYLE),
            rx.select(["All", *DEPARTMENTS], value=StudentsState.dept_filter, on_change=StudentsState.set_dept_filter),
            rx.select(["All", "Not set", *SEMESTERS], value=StudentsState.semester_filter, on_change=StudentsState.set_semester_filter),
            rx.select(["All", *SECTIONS], value=StudentsState.section_filter, on_change=StudentsState.set_section_filter),
            rx.button("Apply", on_click=StudentsState.load_students, style=styles.BTN_SECONDARY_STYLE),
            wrap="wrap",
            gap="10px",
            align="center",
            width="100%",
        ),
        rx.box(
            rx.cond(
                StudentsState.students.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Roll No."),
                            table_header_cell("Student & Contact"),
                            table_header_cell("Department"),
                            table_header_cell("Sem / Sec"),
                            table_header_cell("Active", align="right"),
                            table_header_cell("Unpaid Fines", align="right"),
                            table_header_cell("Actions", align="right"),
                        )
                    ),
                    rx.table.body(rx.foreach(StudentsState.students, _student_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No students match your filters."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        form_dialog,
        archive_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Students", content)


def _profile_loan_row(ln: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(ln["title"], font_weight="600", font_size="13px"), padding="9px 12px"),
        rx.table.cell(rx.text(ln["accession_no"], font_size="12px", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
        rx.table.cell(rx.text(ln["issued_at"], font_size="12px", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
        rx.table.cell(rx.text(ln["issued_by"], font_size="12px", color=styles.TEXT_SECONDARY, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(rx.text(ln["due_date"], font_size="12px", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
        rx.table.cell(rx.text(ln["returned_at"], font_size="12px", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
        rx.table.cell(rx.text(ln["returned_to"], font_size="12px", color=styles.TEXT_SECONDARY, white_space="nowrap"), padding="9px 12px"),
        rx.table.cell(status_text(ln["condition"]), padding="9px 12px"),
        rx.table.cell(status_text(ln["status"]), padding="9px 12px"),
    )


def _profile_fine_row(f: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(f["receipt_no"], font_size="12px", font_weight="600", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
        rx.table.cell(rx.text(f["fine_type"], font_size="12.5px", text_transform="capitalize"), padding="9px 12px"),
        rx.table.cell(rx.text("Rs. " + f["amount"], font_size="12.5px", style=styles.MONO_NUM_STYLE, font_weight="600"), padding="9px 12px"),
        rx.table.cell(rx.text(f["detail"], font_size="12px", color=styles.TEXT_SECONDARY), padding="9px 12px"),
        rx.table.cell(status_text(f["status"]), padding="9px 12px"),
        rx.table.cell(rx.text(f["paid_at"], font_size="12px", style=styles.MONO_NUM_STYLE), padding="9px 12px"),
    )


def student_profile_page() -> rx.Component:
    content = rx.cond(
        StudentsState.profile_not_found,
        empty_state("Student profile not found.", "Return to the Students directory to pick a valid record."),
        rx.vstack(
            page_header(
                StudentsState.profile_name,
                StudentsState.profile_roll + " · " + StudentsState.profile_dept + " · " + StudentsState.profile_semester + " · Section " + StudentsState.profile_section,
                rx.link(rx.button("Back to Students", style=styles.BTN_SECONDARY_STYLE), href="/students"),
            ),
            rx.grid(
                kpi_card("Faculty", StudentsState.profile_faculty, StudentsState.profile_email),
                kpi_card("Contact Phone", StudentsState.profile_phone, "Registered mobile"),
                kpi_card("Active Loans", StudentsState.profile_active_count, "Currently borrowed", tone="info"),
                kpi_card("Unpaid Fines (Rs.)", StudentsState.profile_unpaid, "Outstanding balance", tone="warn"),
                columns=rx.breakpoints(initial="1", sm="2", lg="4"),
                spacing="4",
                width="100%",
            ),
            rx.vstack(
                rx.text("Full Borrowing History", font_size="15px", font_weight="600", color=styles.TEXT_PRIMARY),
                rx.box(
                    rx.cond(
                        StudentsState.profile_loans.length() > 0,
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    table_header_cell("Book"),
                                    table_header_cell("Accession"),
                                    table_header_cell("Issued"),
                                    table_header_cell("Issued By"),
                                    table_header_cell("Due"),
                                    table_header_cell("Returned"),
                                    table_header_cell("Received By"),
                                    table_header_cell("Condition"),
                                    table_header_cell("Status"),
                                )
                            ),
                            rx.table.body(rx.foreach(StudentsState.profile_loans, _profile_loan_row)),
                            width="100%",
                            size="2",
                        ),
                        empty_state("No borrowing records yet."),
                    ),
                    style=styles.TABLE_WRAPPER_STYLE,
                ),
                spacing="2",
                width="100%",
            ),
            rx.vstack(
                rx.text("Fine History", font_size="15px", font_weight="600", color=styles.TEXT_PRIMARY),
                rx.box(
                    rx.cond(
                        StudentsState.profile_fines.length() > 0,
                        rx.table.root(
                            rx.table.header(
                                rx.table.row(
                                    table_header_cell("Receipt"),
                                    table_header_cell("Type"),
                                    table_header_cell("Amount"),
                                    table_header_cell("Calculation"),
                                    table_header_cell("Status"),
                                    table_header_cell("Paid Date"),
                                )
                            ),
                            rx.table.body(rx.foreach(StudentsState.profile_fines, _profile_fine_row)),
                            width="100%",
                            size="2",
                        ),
                        empty_state("No fines recorded for this student."),
                    ),
                    style=styles.TABLE_WRAPPER_STYLE,
                ),
                spacing="2",
                width="100%",
            ),
            spacing="5",
            width="100%",
        ),
    )
    return app_shell("Student Profile", content)
