"""Orchestrator that wires parsing and validation together.

This is the public entry point for programmatic use. It is deliberately thin:
it parses once, then runs each validator over the shared context and collects
results. Validators are injected, so callers can add, remove or reorder checks
without touching this class.
"""

from __future__ import annotations

from typing import List, Optional

from .config import ReviewConfig
from .domain.models import ReviewReport
from .domain.workbook import Workbook
from .parsing import WorkbookParser
from .validation import default_validators
from .validation.base import Validator, ValidatorContext


class ModelReviewer:
    """Runs a suite of validators against a parsed workbook."""

    def __init__(
        self,
        validators: Optional[List[Validator]] = None,
        config: Optional[ReviewConfig] = None,
        parser: Optional[WorkbookParser] = None,
    ) -> None:
        self.validators = validators if validators is not None else default_validators()
        self.config = config or ReviewConfig()
        self.parser = parser or WorkbookParser()

    def review_path(self, path: str) -> ReviewReport:
        """Parse the workbook at ``path`` and review it."""
        workbook = self.parser.parse(path)
        return self.review_workbook(workbook)

    def review_workbook(self, workbook: Workbook) -> ReviewReport:
        """Review an already-parsed workbook (useful for tests)."""
        context = ValidatorContext(workbook=workbook, config=self.config)
        report = ReviewReport(workbook_path=workbook.path)
        for validator in self.validators:
            report.results.append(validator.validate(context))
        return report


def review_workbook(
    path: str, config: Optional[ReviewConfig] = None
) -> ReviewReport:
    """Convenience one-shot helper for the common case."""
    return ModelReviewer(config=config).review_path(path)
