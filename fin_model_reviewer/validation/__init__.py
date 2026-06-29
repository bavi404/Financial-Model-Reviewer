"""Validation layer: independent, read-only checks over a parsed workbook.

Each validator subclasses :class:`~fin_model_reviewer.validation.base.Validator`
and is fully self-contained. The :func:`default_validators` factory returns the
standard suite; callers can also assemble their own list.
"""

from typing import List

from .base import Validator, ValidatorContext
from .structure import StructureValidator
from .consistency import ConsistencyValidator
from .assumptions import AssumptionsValidator
from .returns import ReturnsValidator
from .hygiene import HygieneValidator


def default_validators() -> List[Validator]:
    """Return the standard review suite in execution order."""
    return [
        StructureValidator(),
        ConsistencyValidator(),
        AssumptionsValidator(),
        ReturnsValidator(),
        HygieneValidator(),
    ]


__all__ = [
    "Validator",
    "ValidatorContext",
    "StructureValidator",
    "ConsistencyValidator",
    "AssumptionsValidator",
    "ReturnsValidator",
    "HygieneValidator",
    "default_validators",
]
