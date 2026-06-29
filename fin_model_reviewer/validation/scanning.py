"""Shared, side-effect-free helpers for locating labelled values.

Financial models overwhelmingly follow a "label in one column, value in the
next" layout. These helpers encapsulate that heuristic so individual validators
don't each reinvent it. They operate purely on domain objects.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List, Optional

from openpyxl.utils import get_column_letter

from ..domain.workbook import Cell, Sheet, Workbook


@dataclass(frozen=True)
class LabelledValue:
    """A text label paired with the nearest numeric value to its right."""

    sheet: str
    label: str
    label_cell: Cell
    value_cell: Optional[Cell]

    @property
    def value(self):
        return self.value_cell.value if self.value_cell else None

    @property
    def has_numeric_value(self) -> bool:
        return self.value_cell is not None and self.value_cell.is_numeric


def _text(cell: Cell) -> Optional[str]:
    return cell.value.strip() if isinstance(cell.value, str) else None


def normalize_rate(value: float) -> float:
    """Normalise a percentage-like value to a ratio (1.0 == 100%).

    Spreadsheets store percentages two ways and we must disambiguate:

      * ``0.08``  -> already a ratio (8%)              -> 0.08
      * ``8``     -> whole-number percent (8%)         -> 0.08
      * ``3.5``   -> a decimal ratio (350%)            -> 3.5

    Heuristic: only an *integer* greater than 1 is treated as a whole-number
    percent. A non-integer such as ``3.5`` is a genuine ratio and is left as-is,
    so an out-of-range 350% IRR is correctly flagged rather than masked.
    """
    if value > 1.0 and float(value).is_integer():
        return value / 100.0
    return value


def first_numeric_to_right(
    sheet: Sheet, label_cell: Cell, max_scan: int = 50
) -> Optional[Cell]:
    """Return the first numeric cell on the same row, scanning rightward."""
    for col in range(label_cell.column + 1, label_cell.column + 1 + max_scan):
        coord = f"{get_column_letter(col)}{label_cell.row}"
        cell = sheet.cell(coord)
        if cell and cell.is_numeric:
            return cell
    return None


def iter_labelled_values(sheet: Sheet) -> Iterator[LabelledValue]:
    """Yield every text cell paired with the next numeric cell on its row."""
    for cell in sheet.iter_cells():
        label = _text(cell)
        if not label:
            continue
        value_cell = first_numeric_to_right(sheet, cell)
        yield LabelledValue(
            sheet=sheet.name,
            label=label,
            label_cell=cell,
            value_cell=value_cell,
        )


def find_by_keywords(
    workbook: Workbook, keywords: List[str]
) -> List[LabelledValue]:
    """Find labelled values whose label contains any of ``keywords``.

    Matching is case-insensitive and substring-based. Results preserve the
    order sheets are encountered for deterministic reporting.
    """
    lowered = [kw.lower() for kw in keywords]
    matches: List[LabelledValue] = []
    for sheet in workbook.sheets.values():
        for lv in iter_labelled_values(sheet):
            label_lc = lv.label.lower()
            if any(kw in label_lc for kw in lowered):
                matches.append(lv)
    return matches
