"""Structure validator: is the workbook shaped like a model at all?

Checks the high-level skeleton before any deeper analysis is meaningful:
required sheets exist, sheets aren't empty, and nothing critical is hidden.
"""

from __future__ import annotations

from ..domain.models import Severity, ValidationResult
from .base import Validator, ValidatorContext


class StructureValidator(Validator):
    name = "structure"
    description = "Verifies required sheets exist and are populated."

    def validate(self, context: ValidatorContext) -> ValidationResult:
        result = self._new_result()
        wb = context.workbook
        cfg = context.config

        result.metrics["sheet_count"] = len(wb.sheet_names)
        result.metrics["sheets"] = wb.sheet_names

        if not wb.sheet_names:
            result.add(
                self._issue(
                    "EMPTY_WORKBOOK",
                    "Workbook contains no worksheets.",
                    Severity.CRITICAL,
                )
            )
            return result

        for required in cfg.required_sheets:
            sheet = wb.find_sheet(required)
            if sheet is None:
                result.add(
                    self._issue(
                        "MISSING_SHEET",
                        f"Required sheet '{required}' is missing.",
                        Severity.ERROR,
                        details={"expected": required, "found": wb.sheet_names},
                    )
                )
            elif sheet.hidden:
                result.add(
                    self._issue(
                        "HIDDEN_REQUIRED_SHEET",
                        f"Required sheet '{sheet.name}' is hidden.",
                        Severity.WARNING,
                        sheet=sheet.name,
                    )
                )

        for sheet in wb.sheets.values():
            if not sheet.non_empty_cells():
                result.add(
                    self._issue(
                        "EMPTY_SHEET",
                        f"Sheet '{sheet.name}' has no populated cells.",
                        Severity.WARNING,
                        sheet=sheet.name,
                    )
                )

        return result
