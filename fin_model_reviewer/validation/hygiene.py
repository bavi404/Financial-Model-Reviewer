"""Model hygiene validator: cleanliness and auditability of the workbook.

These checks don't decide whether the model is *right*, but whether it is in
publishable shape: no error cells, no magic numbers buried in formulas, and no
forgotten hidden sheets.
"""

from __future__ import annotations

import re

from ..domain.models import Severity, ValidationResult
from .base import Validator, ValidatorContext

# Numeric literals embedded in a formula (excluding row/column refs & ranges).
_NUMBER_IN_FORMULA_RE = re.compile(r"(?<![A-Za-z$:0-9])\d+(?:\.\d+)?")


class HygieneValidator(Validator):
    name = "hygiene"
    description = "Flags error cells, hard-coded plugs and hidden sheets."

    def validate(self, context: ValidatorContext) -> ValidationResult:
        result = self._new_result()
        wb = context.workbook
        cfg = context.config
        error_literals = set(cfg.error_literals)

        error_cells = 0
        hardcoded = 0

        for sheet_name, cell in wb.all_cells():
            # Excel error values, whether cached or typed literally.
            if isinstance(cell.value, str) and cell.value in error_literals:
                error_cells += 1
                result.add(
                    self._issue(
                        "ERROR_CELL",
                        f"Cell contains Excel error '{cell.value}'.",
                        Severity.ERROR,
                        sheet=sheet_name,
                        cell=cell.coordinate,
                        error=cell.value,
                    )
                )

            if (
                cfg.flag_hardcoded_in_formulas
                and cell.is_formula
                and self._has_hardcoded_number(cell.formula or "")
            ):
                hardcoded += 1
                result.add(
                    self._issue(
                        "HARDCODED_IN_FORMULA",
                        (
                            "Formula contains a hard-coded number; consider moving "
                            "it to the assumptions sheet."
                        ),
                        Severity.INFO,
                        sheet=sheet_name,
                        cell=cell.coordinate,
                        formula=cell.formula,
                    )
                )

        for sheet in wb.sheets.values():
            if sheet.hidden:
                result.add(
                    self._issue(
                        "HIDDEN_SHEET",
                        f"Sheet '{sheet.name}' is hidden.",
                        Severity.INFO,
                        sheet=sheet.name,
                    )
                )

        result.metrics["error_cells"] = error_cells
        result.metrics["hardcoded_formulas"] = hardcoded
        return result

    @staticmethod
    def _has_hardcoded_number(formula: str) -> bool:
        body = formula[1:] if formula.startswith("=") else formula
        # Strip quoted strings so numbers inside text don't count.
        body = re.sub(r'"[^"]*"', "", body)
        # Remove cell/range references (A1, $B$2, AA10) before scanning.
        body = re.sub(r"\$?[A-Z]{1,3}\$?\d+", "", body)
        return bool(_NUMBER_IN_FORMULA_RE.search(body))
