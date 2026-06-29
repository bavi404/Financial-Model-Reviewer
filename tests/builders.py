"""Tiny helpers to construct domain workbooks without touching Excel.

Because validators only depend on domain objects, tests can build precise
scenarios in-memory -- no .xlsx fixtures required.
"""

from __future__ import annotations

from typing import Optional

from openpyxl.utils import coordinate_to_tuple

from fin_model_reviewer.domain.workbook import Cell, Sheet, Workbook


def make_cell(coordinate: str, value=None, formula: Optional[str] = None) -> Cell:
    row, col = coordinate_to_tuple(coordinate)
    return Cell(
        coordinate=coordinate.upper(),
        row=row,
        column=col,
        value=value,
        formula=formula,
    )


def make_sheet(name: str, cells: dict, hidden: bool = False) -> Sheet:
    """``cells`` maps coordinate -> value, formula tuple or scalar value."""
    sheet = Sheet(name=name, hidden=hidden)
    for coord, spec in cells.items():
        if isinstance(spec, tuple):
            value, formula = spec
        else:
            value, formula = spec, None
        cell = make_cell(coord, value=value, formula=formula)
        sheet.cells[cell.coordinate] = cell
        sheet.max_row = max(sheet.max_row, cell.row)
        sheet.max_column = max(sheet.max_column, cell.column)
    return sheet


def make_workbook(path: str = "memory.xlsx", **sheets: Sheet) -> Workbook:
    wb = Workbook(path=path)
    for sheet in sheets.values():
        wb.sheets[sheet.name] = sheet
    return wb
