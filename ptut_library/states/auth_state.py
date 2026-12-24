"""Authentication & server-side multi-admin RBAC session state."""

from __future__ import annotations

import reflex as rx

from ptut_library.database import get_session
from ptut_library.models import UserRole
from ptut_library.services.auth_service import (
    authenticate_user,
    create_session_token,
    get_user_by_token,
    register_admin,
    revoke_session_token,
    signup_code_required,
)


class AuthState(rx.State):
    """Global auth state backed by opaque DB session tokens stored in an HTTP cookie."""

    session_token: str = rx.Cookie(
        name="ptut_session",
        max_age=86400,
        same_site="lax",
    )
    user_id: int = 0
    user_username: str = ""
    user_name: str = ""
    user_email: str = ""
    user_role: str = ""  # "admin" | ""
    student_roll: str = ""
    student_dept: str = ""
    is_authenticated: bool = False
    is_checked: bool = False

    # Tab state: "login" | "signup"
    auth_tab: str = "login"

    # Login form fields
    login_username: str = ""
    login_password: str = ""
    login_error: str = ""
    login_success: str = ""

    # Sign Up form fields
    signup_full_name: str = ""
    signup_username: str = ""
    signup_password: str = ""
    signup_confirm_password: str = ""
    signup_code: str = ""
    signup_error: str = ""

    mobile_menu_open: bool = False

    @rx.var
    def is_admin(self) -> bool:
        return self.is_authenticated and self.user_role == UserRole.ADMIN.value

    @rx.var
    def needs_signup_code(self) -> bool:
        return signup_code_required()

    @rx.var
    def is_student(self) -> bool:
        return False

    def set_auth_tab(self, tab: str) -> None:
        self.auth_tab = "signup" if tab == "signup" else "login"
        self.login_error = ""
        self.signup_error = ""
        if self.auth_tab == "signup":
            self.login_success = ""

    def set_login_username(self, value: str) -> None:
        self.login_username = value

    def set_login_password(self, value: str) -> None:
        self.login_password = value

    def set_signup_full_name(self, value: str) -> None:
        self.signup_full_name = value

    def set_signup_username(self, value: str) -> None:
        self.signup_username = value

    def set_signup_password(self, value: str) -> None:
        self.signup_password = value

    def set_signup_confirm_password(self, value: str) -> None:
        self.signup_confirm_password = value

    def set_signup_code(self, value: str) -> None:
        self.signup_code = value

    def toggle_mobile_menu(self) -> None:
        self.mobile_menu_open = not self.mobile_menu_open

    def set_mobile_menu_open(self, value: bool) -> None:
        self.mobile_menu_open = value

    def close_mobile_menu(self) -> None:
        self.mobile_menu_open = False

    def clear_auth_fields(self) -> None:
        self.user_id = 0
        self.user_username = ""
        self.user_name = ""
        self.user_email = ""
        self.user_role = ""
        self.student_roll = ""
        self.student_dept = ""
        self.is_authenticated = False
        self.is_checked = True

    def sync_session(self) -> bool:
        """Re-verify the session cookie against the database (admin only)."""
        if not self.session_token:
            self.clear_auth_fields()
            return False
        with get_session() as session:
            user = get_user_by_token(session, self.session_token)
            if user is None or user.role != UserRole.ADMIN:
                self.session_token = ""
                self.clear_auth_fields()
                return False
            self.user_id = user.id or 0
            self.user_username = user.username
            self.user_name = user.full_name
            self.user_email = user.email or ""
            self.user_role = user.role.value
            self.is_authenticated = True
            self.is_checked = True
            self.student_roll = ""
            self.student_dept = ""
            return True

    def handle_signup(self):
        """Create a new unique Admin account and switch to the Login tab."""
        self.signup_error = ""
        self.login_error = ""
        self.login_success = ""
        try:
            with get_session() as session:
                admin = register_admin(
                    session,
                    full_name=self.signup_full_name,
                    username=self.signup_username,
                    password=self.signup_password,
                    confirm_password=self.signup_confirm_password,
                    signup_code=self.signup_code,
                )
            self.login_username = admin.username
            self.login_password = ""
            self.signup_full_name = ""
            self.signup_username = ""
            self.signup_password = ""
            self.signup_confirm_password = ""
            self.signup_code = ""
            self.auth_tab = "login"
            self.login_success = (
                f"Admin account '{admin.username}' created. Please sign in to open the dashboard."
            )
        except ValueError as exc:
            self.signup_error = str(exc)
        return None

    def handle_login(self):
        """Authenticate an Admin by username and password and open the dashboard."""
        self.login_error = ""
        self.login_success = ""
        username = self.login_username.strip()
        password = self.login_password
        if not username or not password:
            self.login_error = "Enter your username and password."
            return None

        with get_session() as session:
            user = authenticate_user(session, username, password)
            if user is None:
                self.login_error = "Invalid username or password."
                return None
            token = create_session_token(session, user.id or 0)
            self.session_token = token
            self.login_password = ""
            self.sync_session()
            return rx.redirect("/dashboard")

    def handle_logout(self):
        """Revoke DB session token and return to /login."""
        if self.session_token:
            with get_session() as session:
                revoke_session_token(session, self.session_token)
        self.session_token = ""
        self.mobile_menu_open = False
        self.auth_tab = "login"
        self.login_password = ""
        self.login_error = ""
        self.login_success = ""
        self.clear_auth_fields()
        return rx.redirect("/login")

    def require_admin_guard(self):
        """Page on_load guard redirecting unauthenticated users to /login."""
        if not self.sync_session():
            return rx.redirect("/login")
        return None

    def require_user_guard(self):
        """Page on_load guard requiring an authenticated admin."""
        if not self.sync_session():
            return rx.redirect("/login")
        return None

    def root_redirect(self):
        """Redirect signed-in admins to /dashboard and guests to /login."""
        if not self.sync_session():
            return rx.redirect("/login")
        return rx.redirect("/dashboard")

