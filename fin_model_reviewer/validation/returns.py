"""Returns validator: are the headline outputs present and plausible?

Looks for the metrics an investor actually reads -- IRR and equity multiple
(MOIC) -- and sanity-checks them. Implausible or missing return metrics are the
single most common reason a model is quietly wrong.
"""

from __future__ import annotations

from ..domain.models import Severity, ValidationResult
from .base import Validator, ValidatorContext
from .scanning import find_by_keywords, normalize_rate


class ReturnsValidator(Validator):
    name = "returns"
    description = "Checks IRR / MOIC outputs exist and are plausible."

    def validate(self, context: ValidatorContext) -> ValidationResult:
        result = self._new_result()
        cfg = context.config

        irr_items = find_by_keywords(context.workbook, cfg.irr_keywords)
        moic_items = find_by_keywords(context.workbook, cfg.moic_keywords)

        result.metrics["irr_found"] = len(irr_items)
        result.metrics["moic_found"] = len(moic_items)

        if not irr_items:
            result.add(
                self._issue(
                    "NO_IRR",
                    "No IRR metric was found in the model.",
                    Severity.WARNING,
                )
            )
        if not moic_items:
            result.add(
                self._issue(
                    "NO_MOIC",
                    "No equity multiple / MOIC metric was found in the model.",
                    Severity.WARNING,
                )
            )

        for item in irr_items:
            if not item.has_numeric_value:
                continue
            irr = float(item.value)
            normalised = normalize_rate(irr) if irr >= 0 else irr
            if normalised > cfg.max_plausible_irr:
                result.add(
                    self._issue(
                        "IMPLAUSIBLE_IRR",
                        (
                            f"IRR '{item.label}' = {irr} looks implausibly high "
                            f"(> {cfg.max_plausible_irr:.0%})."
                        ),
                        Severity.ERROR,
                        sheet=item.sheet,
                        cell=item.value_cell.coordinate,
                        label=item.label,
                        value=irr,
                    )
                )
            elif normalised < 0:
                result.add(
                    self._issue(
                        "NEGATIVE_IRR",
                        f"IRR '{item.label}' = {irr} is negative.",
                        Severity.INFO,
                        sheet=item.sheet,
                        cell=item.value_cell.coordinate,
                        label=item.label,
                        value=irr,
                    )
                )

        for item in moic_items:
            if not item.has_numeric_value:
                continue
            moic = float(item.value)
            if not (cfg.min_plausible_moic <= moic <= cfg.max_plausible_moic):
                result.add(
                    self._issue(
                        "IMPLAUSIBLE_MOIC",
                        (
                            f"MOIC '{item.label}' = {moic} is outside the plausible "
                            f"range [{cfg.min_plausible_moic}, "
                            f"{cfg.max_plausible_moic}]."
                        ),
                        Severity.ERROR,
                        sheet=item.sheet,
                        cell=item.value_cell.coordinate,
                        label=item.label,
                        value=moic,
                    )
                )

        return result
