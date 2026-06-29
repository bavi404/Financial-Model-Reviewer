"""In-memory representation of a parsed Excel workbook.

These objects are produced by the parsing layer and consumed (read-only) by the
validation layer. They are deliberately decoupled from openpyxl so that:

  * validators never depend on a specific Excel library, and
  * the parsed model can be constructed in tests without any .xlsx file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional, Tuple


@dataclass(frozen=True)
class Cell:
    """A single parsed cell.

    Attributes:
        coordinate: Excel-style coordinate, e.g. ``"B7"``.
        row: 1-based row index.
        column: 1-based column index.
        value: The cached value (result of a formula, or a literal).
        formula: The raw formula string (``"=A1+A2"``) if the cell holds one.
        data_type: openpyxl data-type code ('n', 's', 'f', 'b', ...).
        number_format: The cell's number format string.
    """

    coordinate: str
    row: int
    column: int
    value: Any = None
    formula: Optional[str] = None
    data_type: Optional[str] = None
    number_format: Optional[str] = None

    @property
    def is_formula(self) -> bool:
        return self.formula is not None

    @property
    def is_empty(self) -> bool:
        return self.value is None and self.formula is None

    @property
    def is_numeric(self) -> bool:
        return isinstance(self.value, (int, float)) and not isinstance(self.value, bool)


@dataclass
class Sheet:
    """A single parsed worksheet.

    Cells are stored sparsely (only populated cells are kept) keyed by their
    uppercase coordinate, which keeps memory bounded for large, mostly-empty
    financial templates.
    """

    name: str
    max_row: int = 0
    max_column: int = 0
    cells: Dict[str, Cell] = field(default_factory=dict)
    hidden: bool = False

    def cell(self, coordinate: str) -> Optional[Cell]:
        """Return the cell at ``coordinate`` (e.g. ``"C12"``) or None."""
        return self.cells.get(coordinate.upper())

    def value(self, coordinate: str) -> Any:
        """Return the cached value at ``coordinate`` or None if empty/missing."""
        cell = self.cell(coordinate)
        return cell.value if cell else None

    def iter_cells(self) -> Iterator[Cell]:
        return iter(self.cells.values())

    def non_empty_cells(self) -> List[Cell]:
        return [c for c in self.cells.values() if not c.is_empty]

    def formula_cells(self) -> List[Cell]:
        return [c for c in self.cells.values() if c.is_formula]

    def numeric_cells(self) -> List[Cell]:
        return [c for c in self.cells.values() if c.is_numeric]


@dataclass
class Workbook:
    """A fully parsed workbook plus the metadata validators commonly need."""

    path: str
    sheets: Dict[str, Sheet] = field(default_factory=dict)
    defined_names: Dict[str, str] = field(default_factory=dict)
    properties: Dict[str, Any] = field(default_factory=dict)

    @property
    def sheet_names(self) -> List[str]:
        return list(self.sheets.keys())

    def sheet(self, name: str) -> Optional[Sheet]:
        return self.sheets.get(name)

    def has_sheet(self, name: str) -> bool:
        """Case-insensitive sheet existence check."""
        lowered = name.lower()
        return any(s.lower() == lowered for s in self.sheets)

    def find_sheet(self, name: str) -> Optional[Sheet]:
        """Case-insensitive sheet lookup."""
        lowered = name.lower()
        for sheet_name, sheet in self.sheets.items():
            if sheet_name.lower() == lowered:
                return sheet
        return None

    def all_cells(self) -> Iterator[Tuple[str, Cell]]:
        """Yield ``(sheet_name, cell)`` pairs across the whole workbook."""
        for sheet_name, sheet in self.sheets.items():
            for cell in sheet.iter_cells():
                yield sheet_name, cell
