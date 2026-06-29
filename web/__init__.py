"""Web layer for the financial model reviewer.

A thin, modular FastAPI application that sits *on top of* the
``fin_model_reviewer`` library. It owns only web concerns (HTTP, uploads,
serving the UI); all parsing/validation logic lives in the library.

Layout:
    app.py                 -> FastAPI app factory
    api/routes.py          -> HTTP endpoints
    services/review_service.py -> bridges uploads to the reviewer library
    templates/index.html   -> the single-page Tailwind frontend
"""

from .app import create_app

__all__ = ["create_app"]
