"""The validator contract.

A validator is a small, stateless unit that reads a parsed :class:`Workbook`
(plus shared config) and returns a :class:`ValidationResult`. It must never
mutate the workbook and never perform I/O. This makes validators trivially
parallelizable, individually testable, and safe to compose in any order.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..config import ReviewConfig
from ..domain.models import Issue, Location, Severity, ValidationResult
from ..domain.workbook import Workbook


@dataclass(frozen=True)
class ValidatorContext:
    """Everything a validator is allowed to see."""

    workbook: Workbook
    config: ReviewConfig


class Validator(ABC):
    """Base class for all validators.

    Subclasses implement :meth:`validate`. Helpers are provided so subclasses
    can emit issues without repeating boilerplate.
    """

    #: Stable, unique name used in reports and as a code prefix.
    name: str = "validator"
    #: One-line description of what this validator checks.
    description: str = ""

    @abstractmethod
    def validate(self, context: ValidatorContext) -> ValidationResult:
        """Run the check and return a structured result."""
        raise NotImplementedError

    # -- helpers ------------------------------------------------------------

    def _new_result(self) -> ValidationResult:
        return ValidationResult(validator=self.name)

    def _issue(
        self,
        code: str,
        message: str,
        severity: Severity = Severity.WARNING,
        sheet: str | None = None,
        cell: str | None = None,
        **details: object,
    ) -> Issue:
        """Convenience factory that namespaces ``code`` under the validator."""
        location = Location(sheet=sheet, cell=cell) if (sheet or cell) else None
        return Issue(
            code=f"{self.name.upper()}_{code}",
            message=message,
            severity=severity,
            location=location,
            details=dict(details),
        )
