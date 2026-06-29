"""A lightweight Excel formula reference extractor.

This is *not* a formula engine. It only pulls out the cell/range references a
formula points at so the consistency validator can check that those targets
exist and aren't blank. String literals are stripped first to avoid matching
"A1" inside quoted text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

# Matches an optional sheet qualifier followed by a cell or range.
#   'P&L'!B12   Sheet1!A1:C9   A1   $A$1:$B$2
_REF_RE = re.compile(
    r"""
    (?:                                  # optional sheet qualifier
        (?:'(?P<q_sheet>[^']+)'|(?P<sheet>[A-Za-z_][A-Za-z0-9_.]*))
        !
    )?
    (?P<start>\$?[A-Z]{1,3}\$?\d+)        # start cell, e.g. $A$1
    (?::(?P<end>\$?[A-Z]{1,3}\$?\d+))?    # optional :end cell for ranges
    """,
    re.VERBOSE,
)

_STRING_LITERAL_RE = re.compile(r'"[^"]*"')
_FUNC_NAME_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*\s*\(")


@dataclass(frozen=True)
class Reference:
    sheet: Optional[str]
    start: str
    end: Optional[str]

    @property
    def is_range(self) -> bool:
        return self.end is not None


def _strip_noise(formula: str) -> str:
    no_strings = _STRING_LITERAL_RE.sub('""', formula)
    # Blank out function names so e.g. LOG10( isn't read as a reference.
    return _FUNC_NAME_RE.sub("(", no_strings)


def extract_references(formula: str) -> List[Reference]:
    """Return all cell/range references found in ``formula``."""
    if not formula:
        return []
    body = formula[1:] if formula.startswith("=") else formula
    body = _strip_noise(body)

    refs: List[Reference] = []
    for m in _REF_RE.finditer(body):
        sheet = m.group("q_sheet") or m.group("sheet")
        refs.append(
            Reference(
                sheet=sheet,
                start=m.group("start").replace("$", ""),
                end=m.group("end").replace("$", "") if m.group("end") else None,
            )
        )
    return refs
