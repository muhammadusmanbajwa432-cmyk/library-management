"""Main Reflex application entry point for PTUT Library Management System."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.database import init_db
from ptut_library.pages.activity import activity_page
from ptut_library.pages.books import books_page
from ptut_library.pages.circulation import issue_page, lost_page, returns_page
from ptut_library.pages.dashboard import admin_dashboard_page, student_overview_page
from ptut_library.pages.fines import fines_page
from ptut_library.pages.login import login_page
from ptut_library.pages.reports import reports_page
from ptut_library.pages.settings import settings_page
from ptut_library.pages.students import student_profile_page, students_page
from ptut_library.seed import import_pdf_roster_students, remove_default_accounts, seed_database
from ptut_library.states.admin_state import AdminState
from ptut_library.states.auth_state import AuthState
from ptut_library.states.books_state import BooksState
from ptut_library.states.circulation_state import CirculationState
from ptut_library.states.dashboard_state import DashboardState
from ptut_library.states.fines_state import FinesState
from ptut_library.states.students_state import StudentsState
from ptut_library.web_hosting import serve_frontend

# Ensure SQLModel tables, no default logins, sample PTUT dataset, and 201 PDF roster students exist.
init_db()
remove_default_accounts()
seed_database()
import_pdf_roster_students()


def index_page() -> rx.Component:
    return rx.center(
        rx.spinner(size="3"),
        min_height="100vh",
        background=styles.BG_CANVAS,
    )


app = rx.App(
    theme=rx.theme(
        appearance="inherit",
        has_background=True,
        radius="medium",
        accent_color="indigo",
    ),
    stylesheets=styles.STYLESHEETS,
    api_transformer=serve_frontend,
    style={
        "font_family": styles.FONT_BODY,
    },
)

app.add_page(index_page, route="/", title="PTUT Library", on_load=AuthState.root_redirect)
app.add_page(login_page, route="/login", title="Sign In · PTUT Library")
app.add_page(admin_dashboard_page, route="/dashboard", title="Dashboard · PTUT Library", on_load=DashboardState.load_admin_dashboard)
app.add_page(student_overview_page, route="/my-library", title="My Library · PTUT Library", on_load=DashboardState.load_student_overview)
app.add_page(books_page, route="/books", title="Books & Copies · PTUT Library", on_load=BooksState.load_books)
app.add_page(students_page, route="/students", title="Students · PTUT Library", on_load=StudentsState.load_students)
app.add_page(student_profile_page, route="/students/[student_id]", title="Student Profile · PTUT Library", on_load=StudentsState.load_profile)
app.add_page(issue_page, route="/issue", title="Issue Book · PTUT Library", on_load=CirculationState.load_issue_desk)
app.add_page(returns_page, route="/returns", title="Returns · PTUT Library", on_load=CirculationState.load_returns_desk)
app.add_page(lost_page, route="/lost", title="Lost & Recovery · PTUT Library", on_load=CirculationState.load_lost_desk)
app.add_page(fines_page, route="/fines", title="Fines & Receipts · PTUT Library", on_load=FinesState.load_fines)
app.add_page(activity_page, route="/activity", title="Activity Log · PTUT Library", on_load=AdminState.load_activity)
app.add_page(reports_page, route="/reports", title="Reports · PTUT Library", on_load=AdminState.load_reports)
app.add_page(settings_page, route="/settings", title="Settings · PTUT Library", on_load=AdminState.load_settings)
