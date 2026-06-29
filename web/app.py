"""FastAPI application factory.

Wires the API router and serves the single-page frontend. Using a factory
(rather than a module-level ``app``) keeps the app configurable and testable.
"""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from .api import router

_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Financial Model Reviewer",
        description="Upload an Excel model, run the validation pipeline, view results.",
        version="0.1.0",
    )

    app.include_router(router)

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        index_path = os.path.join(_TEMPLATES_DIR, "index.html")
        with open(index_path, "r", encoding="utf-8") as fh:
            return HTMLResponse(content=fh.read())

    return app


# Module-level instance so `uvicorn web.app:app` works out of the box.
app = create_app()
