"""Assumptions validator: are the model's inputs sane and hard-coded?

Focuses on the input layer of a model. Rate-like assumptions (growth, discount,
vacancy, margins, ...) are checked for plausible bounds, and assumption values
are expected to be hard-coded inputs rather than formulas referencing elsewhere.
"""

from __future__ import annotations

from ..domain.models import Severity, ValidationResult
from .base import Validator, ValidatorContext
from .scanning import find_by_keywords, normalize_rate


class AssumptionsValidator(Validator):
    name = "assumptions"
    description = "Validates input assumptions for plausibility and form."

    def validate(self, context: ValidatorContext) -> ValidationResult:
        result = self._new_result()
        cfg = context.config

        rate_items = find_by_keywords(context.workbook, cfg.rate_keywords)
        result.metrics["rate_assumptions_found"] = len(rate_items)

        if not rate_items:
            result.add(
                self._issue(
                    "NO_ASSUMPTIONS_FOUND",
                    "No recognisable rate/assumption line items were found.",
                    Severity.INFO,
                )
            )
            return result

        for item in rate_items:
            if not item.has_numeric_value:
                result.add(
                    self._issue(
                        "MISSING_VALUE",
                        f"Assumption '{item.label}' has no numeric value.",
                        Severity.WARNING,
                        sheet=item.sheet,
                        cell=item.label_cell.coordinate,
                        label=item.label,
                    )
                )
                continue

            value = float(item.value)
            vcell = item.value_cell

            rate = normalize_rate(value)
            if not (cfg.min_rate <= rate <= cfg.max_rate):
                result.add(
                    self._issue(
                        "RATE_OUT_OF_RANGE",
                        (
                            f"Assumption '{item.label}' = {value} is outside the "
                            f"plausible range [{cfg.min_rate}, {cfg.max_rate}]."
                        ),
                        Severity.ERROR,
                        sheet=item.sheet,
                        cell=vcell.coordinate,
                        label=item.label,
                        value=value,
                    )
                )

            # Inputs should generally be hard-coded, not derived via formula.
            if vcell.is_formula:
                result.add(
                    self._issue(
                        "ASSUMPTION_IS_FORMULA",
                        (
                            f"Assumption '{item.label}' is a formula; inputs are "
                            "usually hard-coded for auditability."
                        ),
                        Severity.INFO,
                        sheet=item.sheet,
                        cell=vcell.coordinate,
                        label=item.label,
                        formula=vcell.formula,
                    )
                )

        return result
