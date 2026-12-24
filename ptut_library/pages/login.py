"""Single-card admin-only PTUT start page with Sign Up and Login tabs."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.components.ui import field_group
from ptut_library.states.auth_state import AuthState


def _tab_button(label: str, tab_key: str) -> rx.Component:
    is_active = AuthState.auth_tab == tab_key
    return rx.button(
        label,
        on_click=lambda: AuthState.set_auth_tab(tab_key),
        flex="1",
        height="38px",
        font_family=styles.FONT_BODY,
        font_size="13.5px",
        font_weight="600",
        border_radius="7px",
        cursor="pointer",
        background=rx.cond(is_active, styles.BG_SURFACE, "transparent"),
        color=rx.cond(is_active, styles.ACCENT_NAVY, styles.TEXT_SECONDARY),
        box_shadow=rx.cond(is_active, "0 1px 2px rgba(15, 23, 42, 0.08)", "none"),
        border="none",
        transition="all 0.15s ease",
    )


def _error_banner(message: rx.Var[str]) -> rx.Component:
    return rx.cond(
        message != "",
        rx.hstack(
            rx.icon("circle-alert", size=16, color=styles.COLOR_DANGER, flex_shrink="0"),
            rx.text(message, font_size="13px", color=styles.COLOR_DANGER),
            width="100%",
            padding="10px 12px",
            align="center",
            spacing="2",
            background=rx.color_mode_cond(light="#FEF2F2", dark="#450A0A"),
            border=rx.color_mode_cond(light="1px solid #FECACA", dark="1px solid #7F1D1D"),
            border_radius="7px",
        ),
        rx.fragment(),
    )


def _success_banner(message: rx.Var[str]) -> rx.Component:
    return rx.cond(
        message != "",
        rx.hstack(
            rx.icon("circle-check", size=16, color=styles.COLOR_OK, flex_shrink="0"),
            rx.text(message, font_size="13px", color=styles.COLOR_OK),
            width="100%",
            padding="10px 12px",
            align="center",
            spacing="2",
            background=rx.color_mode_cond(light="#F0FDF4", dark="#052E16"),
            border=rx.color_mode_cond(light="1px solid #BBF7D0", dark="1px solid #14532D"),
            border_radius="7px",
        ),
        rx.fragment(),
    )


def _login_form() -> rx.Component:
    return rx.vstack(
        _error_banner(AuthState.login_error),
        _success_banner(AuthState.login_success),
        field_group(
            "Username",
            rx.input(
                placeholder="Enter your admin username",
                value=AuthState.login_username,
                on_change=AuthState.set_login_username,
                style=styles.INPUT_STYLE,
            ),
        ),
        field_group(
            "Password",
            rx.input(
                type="password",
                placeholder="Enter your password",
                value=AuthState.login_password,
                on_change=AuthState.set_login_password,
                style=styles.INPUT_STYLE,
            ),
        ),
        rx.button(
            "Login",
            on_click=AuthState.handle_login,
            width="100%",
            height="42px",
            margin_top="4px",
            style=styles.BTN_PRIMARY_STYLE,
        ),
        spacing="4",
        width="100%",
    )


def _signup_form() -> rx.Component:
    return rx.vstack(
        _error_banner(AuthState.signup_error),
        field_group(
            "Full Name",
            rx.input(
                placeholder="Enter your full name",
                value=AuthState.signup_full_name,
                on_change=AuthState.set_signup_full_name,
                style=styles.INPUT_STYLE,
            ),
        ),
        field_group(
            "Username",
            rx.input(
                placeholder="3–40 characters (letters, numbers, . _ -)",
                value=AuthState.signup_username,
                on_change=AuthState.set_signup_username,
                style=styles.INPUT_STYLE,
            ),
        ),
        field_group(
            "Password",
            rx.input(
                type="password",
                placeholder="At least 8 characters",
                value=AuthState.signup_password,
                on_change=AuthState.set_signup_password,
                style=styles.INPUT_STYLE,
            ),
        ),
        field_group(
            "Confirm Password",
            rx.input(
                type="password",
                placeholder="Re-enter your password",
                value=AuthState.signup_confirm_password,
                on_change=AuthState.set_signup_confirm_password,
                style=styles.INPUT_STYLE,
            ),
        ),
        rx.cond(
            AuthState.needs_signup_code,
            field_group(
                "Sign-up Code",
                rx.input(
                    type="password",
                    placeholder="Ask the library administrator",
                    value=AuthState.signup_code,
                    on_change=AuthState.set_signup_code,
                    style=styles.INPUT_STYLE,
                ),
            ),
            rx.fragment(),
        ),
        rx.button(
            "Sign Up",
            on_click=AuthState.handle_signup,
            width="100%",
            height="42px",
            margin_top="4px",
            style=styles.BTN_PRIMARY_STYLE,
        ),
        spacing="3",
        width="100%",
    )


def login_page() -> rx.Component:
    return rx.center(
        rx.box(
            rx.hstack(
                rx.spacer(),
                rx.button(
                    rx.color_mode_cond(
                        light=rx.icon("moon", size=16),
                        dark=rx.icon("sun", size=16),
                    ),
                    on_click=rx.toggle_color_mode,
                    variant="ghost",
                    color=styles.TEXT_PRIMARY,
                    cursor="pointer",
                    aria_label="Toggle theme",
                ),
                width="100%",
                margin_bottom="-16px",
            ),
            rx.vstack(
                rx.image(
                    src="/ptut_logo.png",
                    alt="Punjab Tianjin University of Technology Logo",
                    width="96px",
                    height="96px",
                    object_fit="contain",
                ),
                rx.heading(
                    "Punjab Tianjin University of Technology",
                    size="5",
                    font_family=styles.FONT_DISPLAY,
                    font_weight="600",
                    color=styles.TEXT_PRIMARY,
                    letter_spacing="-0.02em",
                    line_height="1.25",
                    text_align="center",
                ),
                rx.text(
                    "Library Management System",
                    font_size="14px",
                    font_weight="500",
                    color=styles.TEXT_SECONDARY,
                    text_align="center",
                ),
                spacing="2",
                align="center",
                width="100%",
                margin_bottom="20px",
            ),
            rx.hstack(
                _tab_button("Sign Up", "signup"),
                _tab_button("Login", "login"),
                width="100%",
                padding="4px",
                spacing="1",
                border_radius="9px",
                background=styles.BG_SUBTLE,
                margin_bottom="20px",
            ),
            rx.cond(
                AuthState.auth_tab == "signup",
                _signup_form(),
                _login_form(),
            ),
            width="100%",
            max_width="460px",
            padding=rx.breakpoints(initial="24px 20px 28px 20px", sm="28px 32px 32px 32px"),
            background=styles.BG_SURFACE,
            border=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
            border_radius="14px",
            box_shadow="0 10px 30px rgba(15, 23, 42, 0.06)",
        ),
        min_height="100vh",
        width="100%",
        padding=rx.breakpoints(initial="16px", md="32px"),
        background=styles.BG_CANVAS,
        font_family=styles.FONT_BODY,
    )
