"""Books catalogue and physical accession-copy inventory page."""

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
from ptut_library.constants import BOOK_CATEGORIES
from ptut_library.states.auth_state import AuthState
from ptut_library.states.books_state import BooksState


def _book_row(bk: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.vstack(
                rx.text(bk["title"], font_weight="600", font_size="13.5px", color=styles.TEXT_PRIMARY),
                rx.text(
                    bk["author"] + " · " + bk["edition"] + " · " + bk["publisher"],
                    font_size="12px",
                    color=styles.TEXT_MUTED,
                ),
                spacing="0",
                align="start",
            ),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(bk["isbn"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_SECONDARY, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(bk["category"], font_size="12.5px", color=styles.TEXT_SECONDARY, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text(bk["shelf"], font_size="12.5px", color=styles.TEXT_MUTED, white_space="nowrap"),
            padding="10px 12px",
        ),
        rx.table.cell(
            rx.text("Rs. " + bk["price"], font_size="12.5px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_PRIMARY, white_space="nowrap"),
            padding="10px 12px",
            text_align="right",
        ),
        rx.table.cell(
            rx.text(
                bk["available_copies"] + " / " + bk["total_copies"] + " avail",
                font_size="12.5px",
                style=styles.MONO_NUM_STYLE,
                color=rx.cond(bk["available_copies"] == "0", styles.COLOR_DANGER, styles.COLOR_OK),
                font_weight="600",
                white_space="nowrap",
            ),
            padding="10px 12px",
            text_align="right",
        ),
        rx.table.cell(
            rx.hstack(
                rx.button(
                    "Copies",
                    on_click=lambda: BooksState.open_copies_modal(bk["id"], bk["title"]),
                    size="1",
                    variant="outline",
                    cursor="pointer",
                ),
                rx.cond(
                    AuthState.is_admin,
                    rx.hstack(
                        rx.button(
                            "Edit",
                            on_click=lambda: BooksState.open_edit_book(bk["id"]),
                            size="1",
                            variant="outline",
                            cursor="pointer",
                        ),
                        rx.cond(
                            bk["is_archived"] == "false",
                            rx.button(
                                "Archive",
                                on_click=lambda: BooksState.prompt_archive_book(bk["id"], bk["title"]),
                                size="1",
                                variant="ghost",
                                color=styles.COLOR_DANGER,
                                cursor="pointer",
                            ),
                            rx.text("Archived", font_size="12px", color=styles.TEXT_MUTED),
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


def _copy_row(cp: dict[str, str]) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(cp["accession_no"], font_size="12.5px", font_weight="600", style=styles.MONO_NUM_STYLE), padding="8px 10px"),
        rx.table.cell(status_text(cp["status"]), padding="8px 10px"),
        rx.table.cell(status_text(cp["condition"]), padding="8px 10px"),
        rx.table.cell(rx.text(cp["shelf"], font_size="12.5px", color=styles.TEXT_MUTED), padding="8px 10px"),
        rx.table.cell(rx.text(cp["acquired_at"], font_size="12px", style=styles.MONO_NUM_STYLE, color=styles.TEXT_MUTED), padding="8px 10px"),
        rx.table.cell(
            rx.cond(
                AuthState.is_admin & (cp["status"] == "damaged"),
                rx.button(
                    "Mark Repaired",
                    size="1",
                    variant="outline",
                    cursor="pointer",
                    on_click=lambda: BooksState.mark_copy_repaired(cp["id"]),
                ),
                rx.text("—", font_size="12px", color=styles.TEXT_MUTED),
            ),
            padding="8px 10px",
        ),
    )


def books_page() -> rx.Component:
    book_form_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title(rx.cond(BooksState.editing_book_id == 0, "Add New Book Title", "Edit Book Title")),
                rx.grid(
                    field_group("Title *", rx.input(value=BooksState.f_title, on_change=BooksState.set_f_title, style=styles.INPUT_STYLE)),
                    field_group("Author *", rx.input(value=BooksState.f_author, on_change=BooksState.set_f_author, style=styles.INPUT_STYLE)),
                    field_group("ISBN *", rx.input(value=BooksState.f_isbn, on_change=BooksState.set_f_isbn, style=styles.INPUT_STYLE)),
                    field_group(
                        "Category",
                        rx.select(BOOK_CATEGORIES, value=BooksState.f_category, on_change=BooksState.set_f_category, width="100%"),
                    ),
                    field_group("Publisher", rx.input(value=BooksState.f_publisher, on_change=BooksState.set_f_publisher, style=styles.INPUT_STYLE)),
                    field_group("Edition", rx.input(value=BooksState.f_edition, on_change=BooksState.set_f_edition, style=styles.INPUT_STYLE)),
                    field_group("Price (Rs.) *", rx.input(value=BooksState.f_price, on_change=BooksState.set_f_price, placeholder="e.g. 3200.00", style=styles.INPUT_STYLE)),
                    field_group("Shelf Location", rx.input(value=BooksState.f_shelf, on_change=BooksState.set_f_shelf, style=styles.INPUT_STYLE)),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                ),
                rx.cond(
                    BooksState.editing_book_id == 0,
                    field_group(
                        "Initial Physical Copies (auto-numbered ACC-...)",
                        rx.input(value=BooksState.f_initial_copies, on_change=BooksState.set_f_initial_copies, style=styles.INPUT_STYLE),
                    ),
                    rx.fragment(),
                ),
                field_group(
                    "Description / Notes",
                    rx.text_area(value=BooksState.f_description, on_change=BooksState.set_f_description, width="100%"),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Cancel", on_click=BooksState.close_book_form, style=styles.BTN_SECONDARY_STYLE),
                    rx.button("Save Book", on_click=BooksState.save_book, style=styles.BTN_PRIMARY_STYLE),
                    width="100%",
                    spacing="2",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="640px",
        ),
        open=BooksState.show_book_form,
    )

    copies_dialog = rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.dialog.title("Physical Copies — " + BooksState.selected_book_title),
                rx.text(
                    "Every physical copy is tracked individually with a unique accession number.",
                    font_size="13px",
                    color=styles.TEXT_SECONDARY,
                ),
                rx.box(
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                table_header_cell("Accession No."),
                                table_header_cell("Status"),
                                table_header_cell("Condition"),
                                table_header_cell("Shelf"),
                                table_header_cell("Acquired"),
                                table_header_cell("Action"),
                            )
                        ),
                        rx.table.body(rx.foreach(BooksState.copies_for_selected, _copy_row)),
                        width="100%",
                        size="1",
                    ),
                    style=styles.TABLE_WRAPPER_STYLE,
                    max_height="300px",
                    overflow_y="auto",
                ),
                rx.cond(
                    AuthState.is_admin,
                    rx.vstack(
                        rx.divider(color=styles.BORDER_SUBTLE),
                        rx.text("Add Another Physical Copy", font_size="13px", font_weight="600", color=styles.TEXT_PRIMARY),
                        rx.grid(
                            field_group("Accession No. *", rx.input(placeholder="ACC-2026-00201", value=BooksState.new_accession_no, on_change=BooksState.set_new_accession_no, style=styles.INPUT_STYLE)),
                            field_group("Shelf Override (optional)", rx.input(placeholder="Use title shelf", value=BooksState.new_copy_shelf, on_change=BooksState.set_new_copy_shelf, style=styles.INPUT_STYLE)),
                            columns=rx.breakpoints(initial="1", sm="2"),
                            spacing="3",
                            width="100%",
                        ),
                        rx.button("Add Copy", on_click=BooksState.add_physical_copy, style=styles.BTN_PRIMARY_STYLE),
                        spacing="2",
                        align="start",
                        width="100%",
                    ),
                    rx.fragment(),
                ),
                rx.hstack(
                    rx.spacer(),
                    rx.button("Close", on_click=BooksState.close_copies_dialog, style=styles.BTN_SECONDARY_STYLE),
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            max_width="760px",
        ),
        open=BooksState.show_copies_dialog,
    )

    archive_dialog = rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Archive Book Title"),
            rx.alert_dialog.description(
                "Archive '" + BooksState.archive_target_title + "'? It will be hidden from new issues while preserving all historical borrowing and fine records."
            ),
            rx.hstack(
                rx.spacer(),
                rx.button("Cancel", on_click=BooksState.close_archive_dialog, style=styles.BTN_SECONDARY_STYLE),
                rx.button("Confirm Archive", on_click=BooksState.confirm_archive_book, style=styles.BTN_DANGER_STYLE),
                spacing="2",
                margin_top="16px",
                width="100%",
            ),
        ),
        open=BooksState.show_archive_dialog,
    )

    content = rx.vstack(
        page_header(
            "Books & Physical Copies",
            "Search the PTUT catalogue by title, author, ISBN, category, or accession number.",
            rx.cond(
                AuthState.is_admin,
                rx.button(rx.icon("plus", size=15), "Add Book", on_click=BooksState.open_add_book, style=styles.BTN_PRIMARY_STYLE),
                rx.fragment(),
            ),
        ),
        feedback_banner(BooksState.error_msg, BooksState.success_msg, BooksState.clear_messages),
        rx.flex(
            rx.input(
                placeholder="Search title, author, ISBN, or accession no...",
                value=BooksState.search_query,
                on_change=BooksState.set_search_query,
                max_width="380px",
                style=styles.INPUT_STYLE,
            ),
            rx.select(
                ["All", *BOOK_CATEGORIES],
                value=BooksState.category_filter,
                on_change=BooksState.set_category_filter,
            ),
            rx.cond(
                AuthState.is_admin,
                rx.checkbox(
                    "Show archived",
                    checked=BooksState.include_archived,
                    on_change=BooksState.set_include_archived,
                ),
                rx.fragment(),
            ),
            rx.button("Apply", on_click=BooksState.apply_filters, style=styles.BTN_SECONDARY_STYLE),
            wrap="wrap",
            gap="10px",
            align="center",
            width="100%",
        ),
        rx.box(
            rx.cond(
                BooksState.books.length() > 0,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            table_header_cell("Title / Author / Edition"),
                            table_header_cell("ISBN"),
                            table_header_cell("Category"),
                            table_header_cell("Shelf Location"),
                            table_header_cell("Price", align="right"),
                            table_header_cell("Copies", align="right"),
                            table_header_cell("Actions", align="right"),
                        )
                    ),
                    rx.table.body(rx.foreach(BooksState.books, _book_row)),
                    width="100%",
                    size="2",
                ),
                empty_state("No matching books found.", "Try clearing your search or category filter."),
            ),
            style=styles.TABLE_WRAPPER_STYLE,
        ),
        book_form_dialog,
        copies_dialog,
        archive_dialog,
        spacing="4",
        width="100%",
    )
    return app_shell("Books & Copies", content)
