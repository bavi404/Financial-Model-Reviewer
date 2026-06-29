"""Bridges an uploaded workbook to the reviewer library.

The service is intentionally framework-agnostic: it accepts raw bytes + a
filename and returns a plain dict. It knows nothing about FastAPI, which keeps
it unit-testable without spinning up a server.
"""

from __future__ import annotations

import os
import tempfile
from typing import Any, Dict, Optional

from fin_model_reviewer.config import ReviewConfig
from fin_model_reviewer.parsing import ParsingError
from fin_model_reviewer.reviewer import ModelReviewer

_ALLOWED_EXTENSIONS = {".xlsx", ".xlsm"}
_MAX_BYTES = 10 * 1024 * 1024  # 10 MB guardrail for an MVP


class UploadValidationError(Exception):
    """Raised when an upload is rejected before parsing (bad type/size)."""


class ReviewService:
    """Runs the review pipeline against uploaded workbook bytes."""

    def __init__(self, reviewer: Optional[ModelReviewer] = None) -> None:
        # A single reviewer (with default validators) is reused across requests.
        self._reviewer = reviewer or ModelReviewer(config=ReviewConfig())

    def review_upload(self, filename: str, content: bytes) -> Dict[str, Any]:
        """Validate, persist to a temp file, review, and return a JSON-able dict."""
        self._guard_upload(filename, content)

        # openpyxl needs a real path; write to a temp file and clean up after.
        suffix = os.path.splitext(filename)[1] or ".xlsx"
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=suffix
            ) as tmp:
                tmp.write(content)
                tmp_path = tmp.name

            report = self._reviewer.review_path(tmp_path)
            payload = report.to_dict()
            # Report the user-facing name, not the temp path.
            payload["workbook_path"] = filename
            return payload
        except ParsingError as exc:
            raise UploadValidationError(str(exc)) from exc
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    @staticmethod
    def _guard_upload(filename: str, content: bytes) -> None:
        if not filename:
            raise UploadValidationError("No file was provided.")
        ext = os.path.splitext(filename)[1].lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise UploadValidationError(
                f"Unsupported file type '{ext or '?'}'. "
                f"Allowed: {', '.join(sorted(_ALLOWED_EXTENSIONS))}."
            )
        if not content:
            raise UploadValidationError("Uploaded file is empty.")
        if len(content) > _MAX_BYTES:
            raise UploadValidationError(
                f"File is too large ({len(content)} bytes); limit is {_MAX_BYTES}."
            )
