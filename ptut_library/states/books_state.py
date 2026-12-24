"""Books and physical accession-copy inventory state (Admin CRUD + Student search)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import reflex as rx
from sqlmodel import asc, select

from ptut_library.constants import BOOK_CATEGORIES
from ptut_library.database import get_session
from ptut_library.models import (
    ActivityAction,
    Book,
    BookCondition,
    BookCopy,
    CopyStatus,
)
from ptut_library.services.audit_service import log_activity
from ptut_library.services.auth_service import require_admin
from ptut_library.states.auth_state import AuthState


class BooksState(rx.State):
    """Manages bibliographic titles and individual physical accession copies."""

    books: list[dict[str, str]] = []
    copies_for_selected: list[dict[str, str]] = []
    search_query: str = ""
    category_filter: str = "All"
    include_archived: bool = False

    selected_book_id: int = 0
    selected_book_title: str = ""
    show_copies_dialog: bool = False
    show_book_form: bool = False
    editing_book_id: int = 0

    # Book form fields
    f_title: str = ""
    f_author: str = ""
    f_isbn: str = ""
    f_category: str = BOOK_CATEGORIES[0]
    f_publisher: str = ""
    f_edition: str = ""
    f_price: str = ""
    f_shelf: str = ""
    f_description: str = ""
    f_initial_copies: str = "1"

    # New copy form
    new_accession_no: str = ""
    new_copy_shelf: str = ""
    new_copy_notes: str = ""

    # Archive confirm dialog
    archive_target_id: int = 0
    archive_target_title: str = ""
    show_archive_dialog: bool = False

    error_msg: str = ""
    success_msg: str = ""

    def clear_messages(self) -> None:
        self.error_msg = ""
        self.success_msg = ""

    def set_search_query(self, value: str) -> None:
        self.search_query = value

    def set_category_filter(self, value: str) -> None:
        self.category_filter = value

    def set_include_archived(self, value: bool) -> None:
        self.include_archived = value

    def set_f_title(self, v: str) -> None: self.f_title = v
    def set_f_author(self, v: str) -> None: self.f_author = v
    def set_f_isbn(self, v: str) -> None: self.f_isbn = v
    def set_f_category(self, v: str) -> None: self.f_category = v
    def set_f_publisher(self, v: str) -> None: self.f_publisher = v
    def set_f_edition(self, v: str) -> None: self.f_edition = v
    def set_f_price(self, v: str) -> None: self.f_price = v
    def set_f_shelf(self, v: str) -> None: self.f_shelf = v
    def set_f_description(self, v: str) -> None: self.f_description = v
    def set_f_initial_copies(self, v: str) -> None: self.f_initial_copies = v

    def set_new_accession_no(self, v: str) -> None: self.new_accession_no = v
    def set_new_copy_shelf(self, v: str) -> None: self.new_copy_shelf = v
    def set_new_copy_notes(self, v: str) -> None: self.new_copy_notes = v

    def close_book_form(self) -> None:
        self.show_book_form = False

    def close_copies_dialog(self) -> None:
        self.show_copies_dialog = False

    def close_archive_dialog(self) -> None:
        self.show_archive_dialog = False

    async def load_books(self):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")

        with get_session() as session:
            stmt = select(Book).order_by(asc(Book.title))
            if not (auth.is_admin and self.include_archived):
                stmt = stmt.where(Book.is_archived == False)  # noqa: E712
            if self.category_filter and self.category_filter != "All":
                stmt = stmt.where(Book.category == self.category_filter)
            rows = session.exec(stmt).all()

            q = self.search_query.strip().lower()
            items: list[dict[str, str]] = []
            for bk in rows:
                copies = session.exec(
                    select(BookCopy).where(BookCopy.book_id == bk.id)
                ).all()
                acc_match = any(q in c.accession_no.lower() for c in copies) if q else False
                if q and not (
                    q in bk.title.lower()
                    or q in bk.author.lower()
                    or q in bk.isbn.lower()
                    or q in bk.category.lower()
                    or acc_match
                ):
                    continue
                avail = sum(1 for c in copies if c.status == CopyStatus.AVAILABLE)
                issued = sum(1 for c in copies if c.status == CopyStatus.ISSUED)
                damaged = sum(1 for c in copies if c.status == CopyStatus.DAMAGED)
                lost = sum(1 for c in copies if c.status == CopyStatus.LOST)
                items.append(
                    {
                        "id": str(bk.id or 0),
                        "title": bk.title,
                        "author": bk.author,
                        "isbn": bk.isbn,
                        "category": bk.category,
                        "publisher": bk.publisher,
                        "edition": bk.edition,
                        "price": f"{Decimal(bk.price):.2f}",
                        "shelf": bk.shelf_location,
                        "description": bk.description or "",
                        "total_copies": str(len(copies)),
                        "available_copies": str(avail),
                        "issued_copies": str(issued),
                        "damaged_copies": str(damaged),
                        "lost_copies": str(lost),
                        "is_archived": "true" if bk.is_archived else "false",
                    }
                )
            self.books = items
        return None

    async def apply_filters(self):
        return await self.load_books()

    def open_add_book(self) -> None:
        self.clear_messages()
        self.editing_book_id = 0
        self.f_title = ""
        self.f_author = ""
        self.f_isbn = ""
        self.f_category = BOOK_CATEGORIES[0]
        self.f_publisher = ""
        self.f_edition = "1st Edition"
        self.f_price = ""
        self.f_shelf = "Block A · Rack 1 · Row 1"
        self.f_description = ""
        self.f_initial_copies = "1"
        self.show_book_form = True

    async def open_edit_book(self, book_id_str: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.clear_messages()
        bid = int(book_id_str)
        with get_session() as session:
            bk = session.get(Book, bid)
            if bk is None:
                self.error_msg = "Book not found."
                return None
            self.editing_book_id = bk.id or 0
            self.f_title = bk.title
            self.f_author = bk.author
            self.f_isbn = bk.isbn
            self.f_category = bk.category
            self.f_publisher = bk.publisher
            self.f_edition = bk.edition
            self.f_price = f"{Decimal(bk.price):.2f}"
            self.f_shelf = bk.shelf_location
            self.f_description = bk.description or ""
            self.show_book_form = True
        return None

    async def save_book(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            price = Decimal(self.f_price.strip())
            if price < 0:
                raise InvalidOperation()
        except (InvalidOperation, ValueError):
            self.error_msg = "Enter a valid non-negative book price (in Rs.)."
            return

        if not self.f_title.strip() or not self.f_author.strip() or not self.f_isbn.strip():
            self.error_msg = "Title, Author, and ISBN are required."
            return

        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                dup = session.exec(select(Book).where(Book.isbn == self.f_isbn.strip())).first()
                if dup and dup.id != self.editing_book_id:
                    self.error_msg = f"A book with ISBN {self.f_isbn.strip()} already exists."
                    return

                if self.editing_book_id:
                    bk = session.get(Book, self.editing_book_id)
                    if bk is None:
                        self.error_msg = "Book not found."
                        return
                    bk.title = self.f_title.strip()
                    bk.author = self.f_author.strip()
                    bk.isbn = self.f_isbn.strip()
                    bk.category = self.f_category
                    bk.publisher = self.f_publisher.strip() or "Unknown"
                    bk.edition = self.f_edition.strip() or "1st Edition"
                    bk.price = price
                    bk.shelf_location = self.f_shelf.strip() or "General Shelf"
                    bk.description = self.f_description.strip() or None
                    session.add(bk)
                    log_activity(
                        session,
                        action=ActivityAction.BOOK_UPDATED,
                        actor_user_id=admin.id or 0,
                        book=bk,
                        summary=f"Updated book details for '{bk.title}' (ISBN {bk.isbn}).",
                    )
                    session.commit()
                    self.success_msg = f"Updated '{bk.title}'."
                else:
                    try:
                        qty = int(self.f_initial_copies.strip() or "1")
                        if qty < 1 or qty > 50:
                            raise ValueError()
                    except ValueError:
                        self.error_msg = "Initial copies must be between 1 and 50."
                        return

                    bk = Book(
                        title=self.f_title.strip(),
                        author=self.f_author.strip(),
                        isbn=self.f_isbn.strip(),
                        category=self.f_category,
                        publisher=self.f_publisher.strip() or "Unknown",
                        edition=self.f_edition.strip() or "1st Edition",
                        price=price,
                        shelf_location=self.f_shelf.strip() or "General Shelf",
                        description=self.f_description.strip() or None,
                    )
                    session.add(bk)
                    session.flush()

                    # Generate sequential unique accession numbers
                    existing_count = len(session.exec(select(BookCopy.id)).all())
                    next_num = existing_count + 101
                    year = datetime.now(timezone.utc).year
                    created_nos: list[str] = []
                    for _ in range(qty):
                        while True:
                            acc = f"ACC-{year}-{next_num:05d}"
                            next_num += 1
                            if session.exec(select(BookCopy.id).where(BookCopy.accession_no == acc)).first() is None:
                                break
                        session.add(
                            BookCopy(
                                book_id=bk.id or 0,
                                accession_no=acc,
                                status=CopyStatus.AVAILABLE,
                                condition=BookCondition.GOOD,
                            )
                        )
                        created_nos.append(acc)

                    log_activity(
                        session,
                        action=ActivityAction.BOOK_ADDED,
                        actor_user_id=admin.id or 0,
                        book=bk,
                        summary=f"Added '{bk.title}' with {qty} physical copy(ies): {', '.join(created_nos)}.",
                    )
                    session.commit()
                    self.success_msg = f"Added '{bk.title}' with {qty} accessioned copy(ies)."

            self.show_book_form = False
            await self.load_books()
        except PermissionError as exc:
            self.error_msg = str(exc)

    def prompt_archive_book(self, book_id_str: str, title: str) -> None:
        self.clear_messages()
        self.archive_target_id = int(book_id_str)
        self.archive_target_title = title
        self.show_archive_dialog = True

    async def confirm_archive_book(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                bk = session.get(Book, self.archive_target_id)
                if bk is None:
                    self.error_msg = "Book not found."
                    return
                active_copy = session.exec(
                    select(BookCopy).where(
                        BookCopy.book_id == bk.id,
                        BookCopy.status == CopyStatus.ISSUED,
                    )
                ).first()
                if active_copy:
                    self.error_msg = f"Cannot archive '{bk.title}' while copy {active_copy.accession_no} is issued."
                    self.show_archive_dialog = False
                    return
                bk.is_archived = True
                bk.archived_at = datetime.now(timezone.utc)
                session.add(bk)
                log_activity(
                    session,
                    action=ActivityAction.BOOK_ARCHIVED,
                    actor_user_id=admin.id or 0,
                    book=bk,
                    summary=f"Archived book title '{bk.title}' (history preserved).",
                )
                session.commit()
                self.success_msg = f"Archived '{bk.title}'. Historical transactions remain intact."
            self.show_archive_dialog = False
            await self.load_books()
        except PermissionError as exc:
            self.error_msg = str(exc)

    async def open_copies_modal(self, book_id_str: str, title: str):
        auth = await self.get_state(AuthState)
        if not auth.sync_session():
            return rx.redirect("/login")
        self.clear_messages()
        self.selected_book_id = int(book_id_str)
        self.selected_book_title = title
        self.new_accession_no = ""
        self.new_copy_shelf = ""
        self.new_copy_notes = ""
        self._reload_copies()
        self.show_copies_dialog = True
        return None

    def _reload_copies(self) -> None:
        with get_session() as session:
            copies = session.exec(
                select(BookCopy)
                .where(BookCopy.book_id == self.selected_book_id)
                .order_by(asc(BookCopy.accession_no))
            ).all()
            bk = session.get(Book, self.selected_book_id)
            default_shelf = bk.shelf_location if bk else "—"
            self.copies_for_selected = [
                {
                    "id": str(c.id or 0),
                    "accession_no": c.accession_no,
                    "status": c.status.value,
                    "condition": c.condition.value,
                    "shelf": c.shelf_override or default_shelf,
                    "acquired_at": str(c.acquired_at),
                    "notes": c.notes or "—",
                }
                for c in copies
            ]

    async def add_physical_copy(self):
        auth = await self.get_state(AuthState)
        self.clear_messages()
        acc = self.new_accession_no.strip().upper()
        if not acc:
            self.error_msg = "Enter a unique accession number (e.g. ACC-2026-00201)."
            return
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                if session.exec(select(BookCopy.id).where(BookCopy.accession_no == acc)).first():
                    self.error_msg = f"Accession number '{acc}' already exists."
                    return
                bk = session.get(Book, self.selected_book_id)
                if bk is None:
                    self.error_msg = "Parent book not found."
                    return
                cp = BookCopy(
                    book_id=bk.id or 0,
                    accession_no=acc,
                    status=CopyStatus.AVAILABLE,
                    condition=BookCondition.GOOD,
                    shelf_override=self.new_copy_shelf.strip() or None,
                    notes=self.new_copy_notes.strip() or None,
                )
                session.add(cp)
                session.flush()
                log_activity(
                    session,
                    action=ActivityAction.COPY_ADDED,
                    actor_user_id=admin.id or 0,
                    book=bk,
                    copy=cp,
                    summary=f"Added physical copy {acc} for '{bk.title}'.",
                )
                session.commit()
                self.success_msg = f"Added copy {acc}."
            self.new_accession_no = ""
            self.new_copy_shelf = ""
            self.new_copy_notes = ""
            self._reload_copies()
            await self.load_books()
        except PermissionError as exc:
            self.error_msg = str(exc)

    async def mark_copy_repaired(self, copy_id_str: str):
        """Restore a damaged copy back to available after repair."""
        auth = await self.get_state(AuthState)
        self.clear_messages()
        try:
            with get_session() as session:
                admin = require_admin(session, auth.session_token)
                cp = session.get(BookCopy, int(copy_id_str))
                if cp is None:
                    return
                if cp.status != CopyStatus.DAMAGED:
                    self.error_msg = "Only damaged copies can be marked repaired."
                    return
                bk = session.get(Book, cp.book_id)
                cp.status = CopyStatus.AVAILABLE
                cp.condition = BookCondition.GOOD
                session.add(cp)
                log_activity(
                    session,
                    action=ActivityAction.COPY_UPDATED,
                    actor_user_id=admin.id or 0,
                    book=bk,
                    copy=cp,
                    summary=f"Marked damaged copy {cp.accession_no} repaired and available.",
                )
                session.commit()
                self.success_msg = f"Copy {cp.accession_no} is now available."
            self._reload_copies()
            await self.load_books()
        except PermissionError as exc:
            self.error_msg = str(exc)
