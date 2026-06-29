"""Result contracts: the structured output of a review.

A review produces a :class:`ReviewReport`, which aggregates one
:class:`ValidationResult` per validator, each of which holds zero or more
:class:`Issue` objects. Everything is JSON-serializable via ``to_dict``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, Dict, List, Optional


class Severity(IntEnum):
    """Ordered severity levels (higher == worse).

    Using IntEnum lets callers compare/threshold easily, e.g.
    ``if issue.severity >= Severity.ERROR``.
    """

    INFO = 10
    WARNING = 20
    ERROR = 30
    CRITICAL = 40

    @property
    def label(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class Location:
    """Where in the workbook an issue was found. All fields optional."""

    sheet: Optional[str] = None
    cell: Optional[str] = None

    def __str__(self) -> str:
        if self.sheet and self.cell:
            return f"{self.sheet}!{self.cell}"
        if self.sheet:
            return self.sheet
        if self.cell:
            return self.cell
        return "<workbook>"

    def to_dict(self) -> Dict[str, Any]:
        return {"sheet": self.sheet, "cell": self.cell}


@dataclass(frozen=True)
class Issue:
    """A single finding raised by a validator.

    Attributes:
        code: Stable machine-readable identifier, e.g. ``"STRUCT_MISSING_SHEET"``.
        message: Human-readable explanation.
        severity: How serious the finding is.
        location: Optional workbook location.
        details: Optional structured context (expected/actual values, etc.).
    """

    code: str
    message: str
    severity: Severity = Severity.WARNING
    location: Optional[Location] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "severity": self.severity.label,
            "location": self.location.to_dict() if self.location else None,
            "details": self.details,
        }


@dataclass
class ValidationResult:
    """The outcome of running one validator."""

    validator: str
    issues: List[Issue] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)

    def add(self, issue: Issue) -> None:
        self.issues.append(issue)

    @property
    def passed(self) -> bool:
        """A validator "passes" when it raised nothing of ERROR severity or worse."""
        return self.max_severity is None or self.max_severity < Severity.ERROR

    @property
    def max_severity(self) -> Optional[Severity]:
        if not self.issues:
            return None
        return max(issue.severity for issue in self.issues)

    def issues_by_severity(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for issue in self.issues:
            counts[issue.severity.label] = counts.get(issue.severity.label, 0) + 1
        return counts

    def to_dict(self) -> Dict[str, Any]:
        return {
            "validator": self.validator,
            "passed": self.passed,
            "max_severity": self.max_severity.label if self.max_severity else None,
            "issue_count": len(self.issues),
            "counts_by_severity": self.issues_by_severity(),
            "metrics": self.metrics,
            "issues": [issue.to_dict() for issue in self.issues],
        }


@dataclass
class ReviewReport:
    """Aggregated, structured result of an entire review."""

    workbook_path: str
    results: List[ValidationResult] = field(default_factory=list)

    @property
    def all_issues(self) -> List[Issue]:
        return [issue for result in self.results for issue in result.issues]

    @property
    def passed(self) -> bool:
        return all(result.passed for result in self.results)

    @property
    def max_severity(self) -> Optional[Severity]:
        severities = [
            result.max_severity for result in self.results if result.max_severity
        ]
        return max(severities) if severities else None

    def summary(self) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for issue in self.all_issues:
            counts[issue.severity.label] = counts.get(issue.severity.label, 0) + 1
        return {
            "passed": self.passed,
            "max_severity": self.max_severity.label if self.max_severity else None,
            "total_issues": len(self.all_issues),
            "counts_by_severity": counts,
            "validators_run": len(self.results),
            "validators_failed": sum(1 for r in self.results if not r.passed),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workbook_path": self.workbook_path,
            "summary": self.summary(),
            "results": [result.to_dict() for result in self.results],
        }
