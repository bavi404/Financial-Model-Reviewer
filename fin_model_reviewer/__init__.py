"""AI Financial Model Reviewer.

A modular toolkit that parses an Excel-based financial model and runs a suite
of independent validators against it.

The package is intentionally layered:

    parsing      -> turns an .xlsx workbook into pure, in-memory domain objects
    domain       -> the data contracts shared across layers (no I/O, no logic)
    validation   -> independent validators that only read domain objects
    reporting    -> serializes structured results for humans / machines
    reviewer     -> thin orchestrator wiring the layers together

No layer reaches "up" the stack: validators never touch openpyxl, the parser
never knows what a validator is. This keeps each piece independently testable.
"""

from .domain.models import (
    Severity,
    Issue,
    ValidationResult,
    ReviewReport,
)
from .reviewer import ModelReviewer, review_workbook

__all__ = [
    "Severity",
    "Issue",
    "ValidationResult",
    "ReviewReport",
    "ModelReviewer",
    "review_workbook",
]

__version__ = "0.1.0"
