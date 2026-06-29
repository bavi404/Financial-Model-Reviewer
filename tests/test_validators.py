"""Unit tests for each validator, driven by in-memory workbooks."""

from __future__ import annotations

from fin_model_reviewer.config import ReviewConfig
from fin_model_reviewer.domain.models import Severity
from fin_model_reviewer.validation import (
    AssumptionsValidator,
    ConsistencyValidator,
    HygieneValidator,
    ReturnsValidator,
    StructureValidator,
)
from fin_model_reviewer.validation.base import ValidatorContext

from .builders import make_sheet, make_workbook


def _ctx(workbook, config=None):
    return ValidatorContext(workbook=workbook, config=config or ReviewConfig())


def _codes(result):
    return {issue.code for issue in result.issues}


def test_structure_flags_missing_sheet():
    wb = make_workbook(s=make_sheet("Assumptions", {"A1": "x"}))
    result = StructureValidator().validate(_ctx(wb))
    assert "STRUCTURE_MISSING_SHEET" in _codes(result)
    assert not result.passed  # missing required sheet is an ERROR


def test_structure_passes_when_required_present():
    cfg = ReviewConfig(required_sheets=["Inputs"])
    wb = make_workbook(s=make_sheet("Inputs", {"A1": "header", "A2": 1}))
    result = StructureValidator().validate(_ctx(wb, cfg))
    assert result.passed


def test_consistency_detects_broken_sheet_ref():
    sheet = make_sheet("Cashflow", {"B2": (None, "='Missing'!A1")})
    wb = make_workbook(c=sheet)
    result = ConsistencyValidator().validate(_ctx(wb))
    assert "CONSISTENCY_BROKEN_SHEET_REF" in _codes(result)


def test_consistency_detects_dangling_ref():
    sheet = make_sheet("Cashflow", {"B2": (5, "=A1*2")})  # A1 is empty
    wb = make_workbook(c=sheet)
    result = ConsistencyValidator().validate(_ctx(wb))
    assert "CONSISTENCY_DANGLING_REF" in _codes(result)


def test_assumptions_rate_out_of_range():
    sheet = make_sheet(
        "Assumptions", {"A1": "Growth Rate", "B1": 250}  # 250% -> out of range
    )
    wb = make_workbook(a=sheet)
    result = AssumptionsValidator().validate(_ctx(wb))
    assert "ASSUMPTIONS_RATE_OUT_OF_RANGE" in _codes(result)


def test_assumptions_accepts_whole_number_percent():
    sheet = make_sheet("Assumptions", {"A1": "Discount Rate", "B1": 8})  # 8%
    wb = make_workbook(a=sheet)
    result = AssumptionsValidator().validate(_ctx(wb))
    assert "ASSUMPTIONS_RATE_OUT_OF_RANGE" not in _codes(result)


def test_returns_flags_implausible_irr_and_missing_moic():
    sheet = make_sheet("Returns", {"A1": "Project IRR", "B1": 350})
    wb = make_workbook(r=sheet)
    result = ReturnsValidator().validate(_ctx(wb))
    codes = _codes(result)
    assert "RETURNS_IMPLAUSIBLE_IRR" in codes
    assert "RETURNS_NO_MOIC" in codes


def test_hygiene_flags_error_cell_and_hardcode():
    sheet = make_sheet(
        "Cashflow",
        {
            "A1": "#REF!",
            "B2": (100, "=A2*1.05"),  # hard-coded 1.05
        },
    )
    wb = make_workbook(c=sheet)
    result = HygieneValidator().validate(_ctx(wb))
    codes = _codes(result)
    assert "HYGIENE_ERROR_CELL" in codes
    assert "HYGIENE_HARDCODED_IN_FORMULA" in codes
    # The error cell is ERROR severity.
    assert result.max_severity == Severity.ERROR
