"""Configuration for a review run.

Keeping configuration in one explicit, typed place means validators stay free
of magic constants and the same code can be tuned per-model without edits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class ReviewConfig:
    """Tunable expectations for a financial model review.

    Every validator reads only the fields it needs. Defaults reflect a typical
    real-estate / PE style cash-flow model but are meant to be overridden.
    """

    # --- structure ---------------------------------------------------------
    required_sheets: List[str] = field(
        default_factory=lambda: ["Assumptions", "Cashflow", "Returns"]
    )

    # --- assumptions -------------------------------------------------------
    # Percentage-like assumptions are expected to fall within sane bounds.
    min_rate: float = 0.0
    max_rate: float = 1.0  # 100%
    # Keywords used to recognise assumption-style line items by label.
    rate_keywords: List[str] = field(
        default_factory=lambda: [
            "rate",
            "growth",
            "discount",
            "inflation",
            "margin",
            "vacancy",
            "cap rate",
            "wacc",
        ]
    )

    # --- returns -----------------------------------------------------------
    irr_keywords: List[str] = field(default_factory=lambda: ["irr"])
    moic_keywords: List[str] = field(
        default_factory=lambda: ["moic", "multiple", "equity multiple"]
    )
    # Plausibility bounds; outside these we flag for human review.
    max_plausible_irr: float = 1.0  # 100% IRR
    min_plausible_moic: float = 0.0
    max_plausible_moic: float = 20.0

    # --- hygiene -----------------------------------------------------------
    # Excel error literals that should never survive into a finished model.
    error_literals: List[str] = field(
        default_factory=lambda: [
            "#REF!",
            "#DIV/0!",
            "#VALUE!",
            "#NAME?",
            "#N/A",
            "#NULL!",
            "#NUM!",
        ]
    )
    # Flag hard-coded numbers embedded inside formulas (possible plug).
    flag_hardcoded_in_formulas: bool = True
