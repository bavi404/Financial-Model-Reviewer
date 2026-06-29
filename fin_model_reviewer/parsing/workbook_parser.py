"""Parse an .xlsx workbook into domain objects using openpyxl.

openpyxl can expose either formulas *or* cached values from a single load, not
both at once. To give validators a complete picture we load the workbook twice:

  * ``data_only=False`` -> formula strings (``"=A1+B1"``)
  * ``data_only=True``  -> last computed values cached by Excel

and merge the two into a single :class:`~fin_model_reviewer.domain.workbook.Cell`.

Note: cached values only exist if the file was last saved by a real
spreadsheet application. Files written by openpyxl (and never opened in Excel)
will have ``None`` cached values for formula cells; validators account for this.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

try:
    import openpyxl
    from openpyxl.utils import get_column_letter
except ImportError as exc:  # pragma: no cover - dependency guard
    raise ImportError(
        "openpyxl is required for parsing. Install it with `pip install openpyxl`."
    ) from exc

from ..domain.workbook import Cell, Sheet, Workbook


class ParsingError(Exception):
    """Raised when a workbook cannot be parsed."""


class WorkbookParser:
    """Loads an .xlsx file and produces a :class:`Workbook`.

    The parser performs *no* validation. Its sole responsibility is faithfully
    translating the spreadsheet into the domain model.
    """

    def parse(self, path: str) -> Workbook:
        if not os.path.exists(path):
            raise ParsingError(f"Workbook not found: {path}")

        try:
            formula_wb = openpyxl.load_workbook(
                path, data_only=False, read_only=False
            )
            value_wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
        except Exception as exc:  # openpyxl raises a variety of error types
            raise ParsingError(f"Failed to open workbook '{path}': {exc}") from exc

        workbook = Workbook(
            path=path,
            defined_names=self._extract_defined_names(formula_wb),
            properties=self._extract_properties(formula_wb),
        )

        for ws in formula_wb.worksheets:
            value_ws = value_wb[ws.title] if ws.title in value_wb.sheetnames else None
            workbook.sheets[ws.title] = self._parse_sheet(ws, value_ws)

        formula_wb.close()
        value_wb.close()
        return workbook

    def _parse_sheet(self, ws: Any, value_ws: Optional[Any]) -> Sheet:
        sheet = Sheet(
            name=ws.title,
            max_row=ws.max_row or 0,
            max_column=ws.max_column or 0,
            hidden=ws.sheet_state != "visible",
        )

        for row in ws.iter_rows():
            for cell in row:
                parsed = self._parse_cell(cell, value_ws)
                if parsed is not None:
                    sheet.cells[parsed.coordinate] = parsed

        return sheet

    def _parse_cell(self, cell: Any, value_ws: Optional[Any]) -> Optional[Cell]:
        raw = cell.value
        if raw is None:
            return None  # keep the cell store sparse

        is_formula = isinstance(raw, str) and raw.startswith("=")
        formula = raw if is_formula else None

        if is_formula:
            # Pull the cached computed value from the data_only workbook.
            value = (
                value_ws[cell.coordinate].value if value_ws is not None else None
            )
        else:
            value = raw

        return Cell(
            coordinate=cell.coordinate,
            row=cell.row,
            column=cell.column,
            value=value,
            formula=formula,
            data_type=getattr(cell, "data_type", None),
            number_format=getattr(cell, "number_format", None),
        )

    @staticmethod
    def _extract_defined_names(wb: Any) -> Dict[str, str]:
        names: Dict[str, str] = {}
        try:
            defined = wb.defined_names
            # openpyxl >= 3.1 exposes a dict-like mapping; older versions differ.
            items = defined.items() if hasattr(defined, "items") else []
            for name, dn in items:
                names[name] = getattr(dn, "value", "")
        except Exception:
            # Defined names are non-essential; never fail parsing over them.
            pass
        return names

    @staticmethod
    def _extract_properties(wb: Any) -> Dict[str, Any]:
        props: Dict[str, Any] = {}
        core = getattr(wb, "properties", None)
        if core is not None:
            for attr in ("creator", "title", "created", "modified", "lastModifiedBy"):
                value = getattr(core, attr, None)
                if value is not None:
                    props[attr] = str(value)
        return props
