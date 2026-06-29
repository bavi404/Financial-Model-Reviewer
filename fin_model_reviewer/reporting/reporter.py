"""Serializers for review reports.

``to_json`` is the canonical machine-readable form (everything in the domain
models already knows how to ``to_dict``). ``to_text`` is a compact, grouped
console summary for quick human scanning.
"""

from __future__ import annotations

import json
from typing import List

from ..domain.models import Issue, ReviewReport, Severity

_SEVERITY_MARK = {
    Severity.INFO: "i",
    Severity.WARNING: "!",
    Severity.ERROR: "x",
    Severity.CRITICAL: "X",
}


def to_json(report: ReviewReport, indent: int = 2) -> str:
    """Return the full report as a JSON string."""
    return json.dumps(report.to_dict(), indent=indent, default=str)


def to_text(report: ReviewReport) -> str:
    """Return a human-readable, grouped summary of the report."""
    lines: List[str] = []
    summary = report.summary()

    lines.append("=" * 70)
    lines.append(f"Financial Model Review: {report.workbook_path}")
    lines.append("=" * 70)
    status = "PASS" if summary["passed"] else "FAIL"
    lines.append(
        f"Status: {status}   "
        f"Issues: {summary['total_issues']}   "
        f"Max severity: {summary['max_severity'] or 'none'}"
    )
    if summary["counts_by_severity"]:
        breakdown = ", ".join(
            f"{k}={v}" for k, v in sorted(summary["counts_by_severity"].items())
        )
        lines.append(f"Breakdown: {breakdown}")
    lines.append("")

    for result in report.results:
        marker = "PASS" if result.passed else "FAIL"
        lines.append(f"[{marker}] {result.validator}  ({len(result.issues)} issues)")
        for issue in result.issues:
            lines.append(_format_issue(issue))
        if not result.issues:
            lines.append("    (no issues)")
        lines.append("")

    return "\n".join(lines)


def _format_issue(issue: Issue) -> str:
    mark = _SEVERITY_MARK.get(issue.severity, "?")
    loc = f" @ {issue.location}" if issue.location else ""
    return f"    [{mark}] {issue.code}: {issue.message}{loc}"
