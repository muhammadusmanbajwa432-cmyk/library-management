"""Reflex application configuration for PTUT Library Management System."""

import os
from dotenv import load_dotenv
import reflex as rx

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ptut_library.db")

config = rx.Config(
    app_name="ptut_library",
    db_url=DATABASE_URL,
    tailwind=None,
    frontend_port=int(os.getenv("FRONTEND_PORT", "3001")),
    backend_port=8000,
    telemetry_enabled=False,
)
