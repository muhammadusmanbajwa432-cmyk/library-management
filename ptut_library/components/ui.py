"""Reusable pure-Python Reflex UI building blocks (zero-pill, hairline depth)."""

from __future__ import annotations

import reflex as rx

from ptut_library import styles


def page_header(title: str, subtitle: str, *actions: rx.Component) -> rx.Component:
    """Standard single-row page heading with optional action buttons on the right."""
    return rx.flex(
        rx.vstack(
            rx.heading(
                title,
                size="6",
                font_family=styles.FONT_DISPLAY,
                font_weight="700",
                color=styles.TEXT_PRIMARY,
                letter_spacing="-0.02em",
            ),
            rx.text(
                subtitle,
                font_size="14px",
                color=styles.TEXT_SECONDARY,
                font_family=styles.FONT_BODY,
            ),
            spacing="1",
            align="start",
        ),
        rx.spacer(),
        rx.hstack(*actions, spacing="2", wrap="wrap", align="center"),
        direction=rx.breakpoints(initial="column", md="row"),
        align=rx.breakpoints(initial="start", md="center"),
        width="100%",
        gap="12px",
        margin_bottom="20px",
    )


def kpi_card(label: str, value: rx.Var | str, subtext: rx.Var | str = "", tone: str = "neutral") -> rx.Component:
    """Single-elevation flat KPI metric block using tabular mono numerals."""
    value_color = styles.TEXT_PRIMARY
    if tone == "danger":
        value_color = styles.COLOR_DANGER
    elif tone == "warn":
        value_color = styles.COLOR_WARN
    elif tone == "ok":
        value_color = styles.COLOR_OK
    elif tone == "info":
        value_color = styles.COLOR_INFO

    return rx.box(
        rx.vstack(
            rx.text(
                label,
                font_size="12.5px",
                font_weight="500",
                color=styles.TEXT_SECONDARY,
            ),
            rx.text(
                value,
                font_size="28px",
                font_weight="700",
                line_height="1.15",
                color=value_color,
                style=styles.MONO_NUM_STYLE,
            ),
            rx.cond(
                subtext != "",
                rx.text(subtext, font_size="12px", color=styles.TEXT_MUTED),
                rx.fragment(),
            ),
            spacing="1",
            align="start",
        ),
        style=styles.CARD_STYLE,
    )


def status_text(value: rx.Var | str) -> rx.Component:
    """Zero-pill semantic status text pairing explicit label with accessible color."""
    color_expr = rx.match(
        value,
        ("available", styles.COLOR_OK),
        ("paid", styles.COLOR_OK),
        ("returned", styles.COLOR_OK),
        ("recovered", styles.COLOR_OK),
        ("good", styles.COLOR_OK),
        ("issued", styles.COLOR_INFO),
        ("damaged", styles.COLOR_WARN),
        ("torn", styles.COLOR_WARN),
        ("waived", styles.TEXT_SECONDARY),
        ("archived", styles.TEXT_MUTED),
        ("overdue", styles.COLOR_DANGER),
        ("lost", styles.COLOR_DANGER),
        ("unpaid", styles.COLOR_DANGER),
        styles.TEXT_PRIMARY,
    )
    return rx.text(
        value,
        color=color_expr,
        font_size="12.5px",
        font_weight="600",
        text_transform="capitalize",
        white_space="nowrap",
    )


def feedback_banner(error_msg: rx.Var, success_msg: rx.Var, on_clear: rx.event.EventHandler) -> rx.Component:
    """Inline error/success feedback banner without decorative noise."""
    return rx.vstack(
        rx.cond(
            error_msg != "",
            rx.hstack(
                rx.icon("circle-alert", size=16, color=styles.COLOR_DANGER),
                rx.text(error_msg, font_size="13.5px", color=styles.COLOR_DANGER, flex="1"),
                rx.button(
                    rx.icon("x", size=14),
                    on_click=on_clear,
                    variant="ghost",
                    size="1",
                    cursor="pointer",
                ),
                width="100%",
                padding="10px 14px",
                background=rx.color_mode_cond(light="#FEF2F2", dark="#450A0A"),
                border=rx.color_mode_cond(light="1px solid #FECACA", dark="1px solid #7F1D1D"),
                border_radius="8px",
                align="center",
            ),
            rx.fragment(),
        ),
        rx.cond(
            success_msg != "",
            rx.hstack(
                rx.icon("circle-check", size=16, color=styles.COLOR_OK),
                rx.text(success_msg, font_size="13.5px", color=styles.COLOR_OK, flex="1"),
                rx.button(
                    rx.icon("x", size=14),
                    on_click=on_clear,
                    variant="ghost",
                    size="1",
                    cursor="pointer",
                ),
                width="100%",
                padding="10px 14px",
                background=rx.color_mode_cond(light="#F0FDF4", dark="#052E16"),
                border=rx.color_mode_cond(light="1px solid #BBF7D0", dark="1px solid #14532D"),
                border_radius="8px",
                align="center",
            ),
            rx.fragment(),
        ),
        width="100%",
        spacing="2",
        margin_bottom=rx.cond((error_msg != "") | (success_msg != ""), "16px", "0px"),
    )


def empty_state(message: str, detail: str = "") -> rx.Component:
    """Clean empty table/section placeholder."""
    return rx.center(
        rx.vstack(
            rx.icon("inbox", size=28, color=styles.TEXT_MUTED),
            rx.text(message, font_size="14.5px", font_weight="600", color=styles.TEXT_PRIMARY),
            rx.cond(
                detail != "",
                rx.text(detail, font_size="13px", color=styles.TEXT_SECONDARY, text_align="center"),
                rx.fragment(),
            ),
            spacing="2",
            align="center",
        ),
        padding="40px 20px",
        width="100%",
    )


def field_group(label: str, control: rx.Component) -> rx.Component:
    """Labeled form input block."""
    return rx.vstack(
        rx.text(label, font_size="12.5px", font_weight="600", color=styles.TEXT_SECONDARY),
        control,
        spacing="1",
        align="start",
        width="100%",
    )


def table_header_cell(text: str, align: str = "left") -> rx.Component:
    """Compact styled header cell for Reflex tables."""
    return rx.table.column_header_cell(
        text,
        font_size="12px",
        font_weight="600",
        color=styles.TEXT_SECONDARY,
        text_align=align,
        background=styles.BG_SUBTLE,
        white_space="nowrap",
        padding="10px 12px",
    )
