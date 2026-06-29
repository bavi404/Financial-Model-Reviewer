"""Round-trip tests: write a real .xlsx, parse it, run a full review."""

from __future__ import annotations

import openpyxl

from fin_model_reviewer.parsing import ParsingError, WorkbookParser
from fin_model_reviewer.reporting import to_json, to_text
from fin_model_reviewer.reviewer import ModelReviewer, review_workbook


def _write_sample(path) -> str:
    wb = openpyxl.Workbook()
    assumptions = wb.active
    assumptions.title = "Assumptions"
    assumptions["A1"] = "Discount Rate"
    assumptions["B1"] = 0.08
    assumptions["A2"] = "Growth Rate"
    assumptions["B2"] = 0.03

    cashflow = wb.create_sheet("Cashflow")
    cashflow["A1"] = "Net Cash Flow"
    cashflow["B1"] = 100
    cashflow["B2"] = "=B1*1.05"  # hard-coded growth -> hygiene flag

    returns = wb.create_sheet("Returns")
    returns["A1"] = "Project IRR"
    returns["B1"] = 0.18
    returns["A2"] = "Equity MOIC"
    returns["B2"] = 2.1

    file_path = str(path / "sample.xlsx")
    wb.save(file_path)
    return file_path


def test_parser_round_trip(tmp_path):
    path = _write_sample(tmp_path)
    workbook = WorkbookParser().parse(path)

    assert set(workbook.sheet_names) == {"Assumptions", "Cashflow", "Returns"}
    assert workbook.find_sheet("assumptions").value("B1") == 0.08
    # Formula text is preserved even though the value may be uncached.
    cashflow = workbook.sheet("Cashflow")
    assert cashflow.cell("B2").is_formula
    assert cashflow.cell("B2").formula == "=B1*1.05"


def test_parser_missing_file():
    try:
        WorkbookParser().parse("does_not_exist.xlsx")
    except ParsingError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ParsingError")


def test_full_review_structured_output(tmp_path):
    path = _write_sample(tmp_path)
    report = review_workbook(path)

    # All five validators ran.
    names = {r.validator for r in report.results}
    assert names == {
        "structure",
        "consistency",
        "assumptions",
        "returns",
        "hygiene",
    }

    # Structured serialization works and round-trips through dict.
    as_dict = report.to_dict()
    assert as_dict["summary"]["validators_run"] == 5
    assert "Financial Model Review" in to_text(report)
    assert '"validator"' in to_json(report)


def test_reviewer_uses_injected_validators(tmp_path):
    from fin_model_reviewer.validation import StructureValidator

    path = _write_sample(tmp_path)
    reviewer = ModelReviewer(validators=[StructureValidator()])
    report = reviewer.review_path(path)
    assert len(report.results) == 1
    assert report.results[0].validator == "structure"
