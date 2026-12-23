"""Centralized Python styling tokens for PTUT Library Management System."""

from __future__ import annotations

import reflex as rx

# Single professional font across the app: Inter with system sans-serif fallback
INTER_STACK = "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
FONT_DISPLAY = INTER_STACK
FONT_BODY = INTER_STACK
FONT_MONO = INTER_STACK

# Adaptive Light / Dark palette (60-30-10 rule: Neutral canvas, flat surfaces, Navy accent)
BG_CANVAS = rx.color_mode_cond(light="#F8FAFC", dark="#0B1120")
BG_SURFACE = rx.color_mode_cond(light="#FFFFFF", dark="#111827")
BG_SUBTLE = rx.color_mode_cond(light="#F1F5F9", dark="#1E293B")
BORDER_SUBTLE = rx.color_mode_cond(light="#E2E8F0", dark="#1E293B")
TEXT_PRIMARY = rx.color_mode_cond(light="#0F172A", dark="#F1F5F9")
TEXT_SECONDARY = rx.color_mode_cond(light="#475569", dark="#94A3B8")
TEXT_MUTED = rx.color_mode_cond(light="#64748B", dark="#64748B")

ACCENT_NAVY = rx.color_mode_cond(light="#1E3A8A", dark="#3B82F6")
ACCENT_NAVY_HOVER = rx.color_mode_cond(light="#1E40AF", dark="#60A5FA")
ACCENT_NAVY_SOFT = rx.color_mode_cond(light="#EFF6FF", dark="#172554")
ACCENT_GOLD = rx.color_mode_cond(light="#B45309", dark="#F59E0B")

COLOR_OK = rx.color_mode_cond(light="#15803D", dark="#4ADE80")
COLOR_WARN = rx.color_mode_cond(light="#B45309", dark="#FBBF24")
COLOR_DANGER = rx.color_mode_cond(light="#B91C1C", dark="#F87171")
COLOR_INFO = rx.color_mode_cond(light="#1D4ED8", dark="#60A5FA")

CARD_STYLE: dict[str, object] = {
    "background": BG_SURFACE,
    "border": rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
    "border_radius": "10px",
    "padding": "20px",
    "width": "100%",
}

TABLE_WRAPPER_STYLE: dict[str, object] = {
    "background": BG_SURFACE,
    "border": rx.color_mode_cond(light="1px solid #E2E8F0", dark="1px solid #1E293B"),
    "border_radius": "10px",
    "overflow_x": "auto",
    "width": "100%",
}

INPUT_STYLE: dict[str, object] = {
    "background": BG_SURFACE,
    "border": rx.color_mode_cond(light="1px solid #CBD5E1", dark="1px solid #334155"),
    "color": TEXT_PRIMARY,
    "border_radius": "7px",
    "font_family": FONT_BODY,
    "font_size": "14px",
    "width": "100%",
}

MONO_NUM_STYLE: dict[str, object] = {
    "font_family": FONT_MONO,
    "font_variant_numeric": "tabular-nums",
}

BTN_PRIMARY_STYLE: dict[str, object] = {
    "background": ACCENT_NAVY,
    "color": "#FFFFFF",
    "border_radius": "7px",
    "padding": "0 16px",
    "height": "38px",
    "font_weight": "600",
    "font_size": "13.5px",
    "cursor": "pointer",
    "white_space": "nowrap",
    "_hover": {"background": ACCENT_NAVY_HOVER},
}

BTN_SECONDARY_STYLE: dict[str, object] = {
    "background": BG_SURFACE,
    "color": TEXT_PRIMARY,
    "border": rx.color_mode_cond(light="1px solid #CBD5E1", dark="1px solid #334155"),
    "border_radius": "7px",
    "padding": "0 14px",
    "height": "38px",
    "font_weight": "500",
    "font_size": "13.5px",
    "cursor": "pointer",
    "white_space": "nowrap",
    "_hover": {"background": BG_SUBTLE},
}

BTN_DANGER_STYLE: dict[str, object] = {
    "background": rx.color_mode_cond(light="#DC2626", dark="#B91C1C"),
    "color": "#FFFFFF",
    "border_radius": "7px",
    "padding": "0 14px",
    "height": "38px",
    "font_weight": "600",
    "font_size": "13.5px",
    "cursor": "pointer",
    "white_space": "nowrap",
}

STYLESHEETS: list[str] = [
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap",
]
