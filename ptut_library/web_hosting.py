"""Serve the built web pages and the backend from one address when hosted online.

On your own computer Reflex runs two servers and this module does nothing. Hosting
services expose a single port, so there FRONTEND_DIR points at the built pages.
"""

from __future__ import annotations

import os
from pathlib import Path

from starlette.responses import FileResponse, PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

# Addresses that belong to the Reflex backend rather than to a page.
BACKEND_PATHS = ("/_event", "/ping", "/_health")

# Pages whose address contains a value, such as /students/12.
DYNAMIC_PAGES = {"students": "students/[student_id]"}


def find_page_file(root: Path, url_path: str) -> Path | None:
    """Return the built file for an address, or None when there is no such page."""
    root = root.resolve()
    relative = url_path.strip("/")
    candidates = [relative, f"{relative}/index.html"]
    parent, _, value = relative.partition("/")
    if value and "/" not in value and parent in DYNAMIC_PAGES:
        candidates.append(f"{DYNAMIC_PAGES[parent]}/index.html")

    for candidate in candidates:
        path = (root / candidate.lstrip("/")).resolve()
        # The is_relative_to check stops addresses such as /../.env leaving the folder.
        if path.is_relative_to(root) and path.is_file():
            return path
    return None


def serve_frontend(backend: ASGIApp) -> ASGIApp:
    """Wrap the Reflex backend so page requests are answered from FRONTEND_DIR."""
    frontend_dir = os.getenv("FRONTEND_DIR", "")
    if not frontend_dir:
        return backend
    root = Path(frontend_dir)

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        is_page = scope["type"] == "http" and not scope["path"].startswith(BACKEND_PATHS)
        if not is_page:
            await backend(scope, receive, send)
            return

        page = find_page_file(root, scope["path"])
        if page is not None:
            response = FileResponse(page)
        elif (root / "404.html").is_file():
            response = FileResponse(root / "404.html", status_code=404)
        else:
            response = PlainTextResponse("Page not found.", status_code=404)
        await response(scope, receive, send)

    return app
