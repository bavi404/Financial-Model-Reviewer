"""Internal consistency validator: do the formulas hang together?

Without re-implementing Excel, this validator checks reference integrity, which
catches the most common ways a model silently breaks:

  * a formula points at a sheet that doesn't exist (broken cross-sheet link);
  * a formula depends on a single cell that is empty (dangling input / plug);
  * formula cells have no cached value, implying the file was never recalculated
    (so every downstream number is suspect).
"""

from __future__ import annotations

from ..domain.models import Severity, ValidationResult
from .base import Validator, ValidatorContext
from .references import extract_references


class ConsistencyValidator(Validator):
    name = "consistency"
    description = "Checks formula reference integrity across the workbook."

    def validate(self, context: ValidatorContext) -> ValidationResult:
        result = self._new_result()
        wb = context.workbook

        formula_count = 0
        uncomputed = 0

        for sheet_name, cell in wb.all_cells():
            if not cell.is_formula:
                continue
            formula_count += 1
            sheet = wb.sheets[sheet_name]

            if cell.value is None:
                uncomputed += 1

            for ref in extract_references(cell.formula or ""):
                self._check_reference(result, wb, sheet, cell, ref)

        # If a large share of formulas have no cached value, the workbook was
        # almost certainly never recalculated by Excel.
        if formula_count and uncomputed / formula_count > 0.5:
            result.add(
                self._issue(
                    "NOT_RECALCULATED",
                    (
                        f"{uncomputed}/{formula_count} formula cells have no cached "
                        "value; the workbook may not have been recalculated."
                    ),
                    Severity.WARNING,
                    details={"uncomputed": uncomputed, "formulas": formula_count},
                )
            )

        result.metrics["formula_count"] = formula_count
        result.metrics["uncomputed_formulas"] = uncomputed
        return result

    def _check_reference(self, result, wb, sheet, cell, ref) -> None:
        # 1. Cross-sheet reference to a non-existent sheet.
        target_sheet = sheet
        if ref.sheet is not None:
            found = wb.find_sheet(ref.sheet)
            if found is None:
                result.add(
                    self._issue(
                        "BROKEN_SHEET_REF",
                        (
                            f"Formula references sheet '{ref.sheet}', "
                            "which does not exist."
                        ),
                        Severity.ERROR,
                        sheet=sheet.name,
                        cell=cell.coordinate,
                        formula=cell.formula,
                        missing_sheet=ref.sheet,
                    )
                )
                return
            target_sheet = found

        # 2. Single-cell reference pointing at an empty cell (dangling input).
        if not ref.is_range:
            target = target_sheet.cell(ref.start)
            if target is None or target.is_empty:
                result.add(
                    self._issue(
                        "DANGLING_REF",
                        (
                            f"Formula depends on empty cell "
                            f"{target_sheet.name}!{ref.start}."
                        ),
                        Severity.WARNING,
                        sheet=sheet.name,
                        cell=cell.coordinate,
                        formula=cell.formula,
                        target=f"{target_sheet.name}!{ref.start}",
                    )
                )
