"""Responsive authenticated shell (248px sidebar + mobile drawer + top bar)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles
from ptut_library.states.auth_state import AuthState


def _nav_link(label: str, icon_name: str, href: str) -> rx.Component:
    return rx.link(
        rx.hstack(
            rx.icon(icon_name, size=17, color=styles.TEXT_SECONDARY),
            rx.text(
                label,
                font_size="13.5px",
                font_weight="500",
                color=styles.TEXT_PRIMARY,
                white_space="nowrap",
            ),
            spacing="3",
            align="center",
            width="100%",
            padding="9px 12px",
            border_radius="7px",
            _hover={"background": styles.BG_SUBTLE},
        ),
        href=href,
        underline="none",
        width="100%",
        on_click=AuthState.close_mobile_menu,
    )


def _sidebar_content() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.image(
                src="/ptut_logo.png",
                alt="PTUT Logo",
                width="36px",
                height="36px",
                object_fit="contain",
                flex_shrink="0",
            ),
            rx.vstack(
                rx.text(
                    "PTUT Library",
                    font_family=styles.FONT_DISPLAY,
                    font_size="16px",
                    font_weight="600",
                    color=styles.ACCENT_NAVY,
                    letter_spacing="-0.02em",
                    line_height="1.2",
                ),
                rx.text(
                    "Punjab Tianjin University",
                    font_size="11.5px",
                    color=styles.TEXT_MUTED,
                    line_height="1.2",
                ),
                spacing="0",
                align="start",
            ),
            spacing="3",
            align="center",
            padding="6px 12px 14px 12px",
            border_bottom=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
            width="100%",
        ),
        rx.cond(
            AuthState.is_admin,
            rx.vstack(
                _nav_link("Dashboard", "layout-dashboard", "/dashboard"),
                _nav_link("Books & Copies", "book-open", "/books"),
                _nav_link("Students", "users", "/students"),
                _nav_link("Issue Book", "book-plus", "/issue"),
                _nav_link("Returns", "book-check", "/returns"),
                _nav_link("Lost & Recovery", "search-x", "/lost"),
                _nav_link("Fines & Receipts", "receipt", "/fines"),
                _nav_link("Activity Log", "history", "/activity"),
                _nav_link("Reports", "file-spreadsheet", "/reports"),
                _nav_link("Settings", "settings", "/settings"),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                _nav_link("My Overview", "layout-dashboard", "/my-library"),
                _nav_link("Search Catalogue", "book-open", "/books"),
                _nav_link("My Fines", "receipt", "/fines"),
                spacing="1",
                width="100%",
            ),
        ),
        rx.spacer(),
        rx.vstack(
            rx.text(AuthState.user_name, font_size="13px", font_weight="600", color=styles.TEXT_PRIMARY),
            rx.text(
                rx.cond(
                    AuthState.user_username != "",
                    "@" + AuthState.user_username + " · Admin",
                    "Admin",
                ),
                font_size="12px",
                color=styles.TEXT_MUTED,
            ),
            rx.button(
                rx.icon("log-out", size=14),
                "Sign Out",
                on_click=AuthState.handle_logout,
                width="100%",
                margin_top="8px",
                style=styles.BTN_SECONDARY_STYLE,
            ),
            spacing="1",
            align="start",
            width="100%",
            padding="12px",
            border_top=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
        ),
        height="100%",
        width="100%",
        spacing="3",
        padding="14px 12px",
    )


def app_shell(page_title: str, content: rx.Component) -> rx.Component:
    """Wrap any authenticated page in the PTUT responsive sidebar + top header shell."""
    return rx.box(
        # Desktop fixed sidebar
        rx.box(
            _sidebar_content(),
            display=rx.breakpoints(initial="none", lg="block"),
            position="fixed",
            left="0",
            top="0",
            bottom="0",
            width="248px",
            background=styles.BG_SURFACE,
            border_right=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
            z_index="20",
        ),
        # Mobile slide-over drawer
        rx.drawer.root(
            rx.drawer.overlay(z_index="40"),
            rx.drawer.portal(
                rx.drawer.content(
                    _sidebar_content(),
                    top="0",
                    left="0",
                    height="100%",
                    width="260px",
                    background=styles.BG_SURFACE,
                    z_index="50",
                ),
            ),
            open=AuthState.mobile_menu_open,
            direction="left",
            on_open_change=AuthState.set_mobile_menu_open,
        ),
        # Main area
        rx.box(
            # Clean single-line top bar
            rx.hstack(
                rx.button(
                    rx.icon("menu", size=18),
                    display=rx.breakpoints(initial="inline-flex", lg="none"),
                    on_click=AuthState.toggle_mobile_menu,
                    variant="ghost",
                    color=styles.TEXT_PRIMARY,
                    cursor="pointer",
                ),
                rx.text(
                    page_title,
                    font_family=styles.FONT_DISPLAY,
                    font_size="15px",
                    font_weight="600",
                    color=styles.TEXT_PRIMARY,
                    white_space="nowrap",
                ),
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
                    aria_label="Toggle dark mode",
                ),
                height="58px",
                padding_x="20px",
                background=styles.BG_SURFACE,
                border_bottom=rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
                position="sticky",
                top="0",
                z_index="15",
                align="center",
                width="100%",
            ),
            # Page content container
            rx.box(
                content,
                padding=rx.breakpoints(initial="16px", md="28px"),
                max_width="1360px",
                margin_x="auto",
                width="100%",
            ),
            margin_left=rx.breakpoints(initial="0px", lg="248px"),
            min_height="100vh",
            background=styles.BG_CANVAS,
        ),
        background=styles.BG_CANVAS,
        min_height="100vh",
        font_family=styles.FONT_BODY,
    )
