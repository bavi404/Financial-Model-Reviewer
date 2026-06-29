"""Generate a small sample financial model for trying out the reviewer.

Run:
    py examples/make_sample_model.py
    py -m fin_model_reviewer examples/sample_model.xlsx
"""

from __future__ import annotations

import os

import openpyxl


def build(path: str) -> None:
    wb = openpyxl.Workbook()

    assumptions = wb.active
    assumptions.title = "Assumptions"
    assumptions["A1"] = "Discount Rate"
    assumptions["B1"] = 0.08
    assumptions["A2"] = "Growth Rate"
    assumptions["B2"] = 0.03
    assumptions["A3"] = "Vacancy Rate"
    assumptions["B3"] = 2.5  # 250% -> intentionally implausible

    cashflow = wb.create_sheet("Cashflow")
    cashflow["A1"] = "Net Cash Flow"
    cashflow["B1"] = 100
    cashflow["B2"] = "=B1*1.05"            # hard-coded growth -> hygiene flag
    cashflow["B3"] = "='Ghost'!A1"          # broken sheet ref -> consistency
    cashflow["B4"] = "=Z99*2"               # dangling ref -> consistency

    returns = wb.create_sheet("Returns")
    returns["A1"] = "Project IRR"
    returns["B1"] = 3.5                      # 350% -> implausible IRR
    # (no MOIC -> returns validator flags missing metric)

    wb.save(path)
    print(f"wrote {path}")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    build(os.path.join(here, "sample_model.xlsx"))
