# AI Financial Model Reviewer

A modular Python toolkit that **parses** an Excel-based financial model and runs
a suite of independent **validators** against it, returning **structured
results**.

The design goal is a clean, layered architecture where each concern is isolated
and independently testable.

## Architecture

```
fin_model_reviewer/
├── domain/              # Pure data contracts (no I/O, no logic)
│   ├── workbook.py      #   Workbook / Sheet / Cell  (parsed model)
│   └── models.py        #   Severity / Issue / ValidationResult / ReviewReport
├── parsing/             # The ONLY layer that imports openpyxl
│   └── workbook_parser.py
├── validation/          # Independent, read-only validators
│   ├── base.py          #   Validator ABC + ValidatorContext
│   ├── scanning.py      #   shared label/value heuristics
│   ├── references.py    #   formula reference extractor
│   ├── structure.py     #   1. structure
│   ├── consistency.py   #   2. internal consistency
│   ├── assumptions.py   #   3. assumptions
│   ├── returns.py       #   4. returns
│   └── hygiene.py       #   5. model hygiene
├── reporting/           # Serialize results (JSON / text)
├── config.py            # All tunable thresholds in one typed place
├── reviewer.py          # Thin orchestrator: parse once, run validators
└── cli.py               # Command-line entry point
```

### Why this shape?

The flow of data is strictly one-directional:

```
.xlsx ──▶ parsing ──▶ domain.Workbook ──▶ validation ──▶ ReviewReport ──▶ reporting
```

* **Parsing is fully separated from validation.** The parser's only job is to
  translate a spreadsheet into plain domain objects. It performs no checks.
* **Validators never import openpyxl.** They read only domain objects, so they
  can be unit-tested against hand-built workbooks with no Excel file at all.
* **Validators are independent and composable.** Each subclasses a small
  `Validator` ABC and is registered in `validation.default_validators()`. Add,
  remove or reorder them without touching the orchestrator.
* **Results are structured.** Every finding is an `Issue` with a stable `code`,
  a `Severity`, a `Location`, and structured `details`; everything serializes to
  JSON via `to_dict()`.

## The five validators

| Validator     | Checks |
|---------------|--------|
| `structure`   | Required sheets exist, are populated, not hidden. |
| `consistency` | Formula reference integrity: broken cross-sheet links, dangling references to empty cells, un-recalculated workbooks. |
| `assumptions` | Rate-like inputs fall within plausible bounds; inputs are hard-coded, not derived. |
| `returns`     | IRR / MOIC exist and are plausible. |
| `hygiene`     | No `#REF!`/`#DIV/0!` error cells, no magic numbers buried in formulas, no stray hidden sheets. |

## Install

```bash
pip install -r requirements.txt
# or, as a package:
pip install -e .
```

## Usage

### Command line

```bash
python -m fin_model_reviewer model.xlsx            # human-readable report
python -m fin_model_reviewer model.xlsx --json     # structured JSON
python -m fin_model_reviewer model.xlsx --require Assumptions Cashflow Returns
```

Exit codes: `0` pass, `1` issues found (ERROR/CRITICAL), `2` parse failure.

### Programmatic

```python
from fin_model_reviewer import review_workbook, Severity

report = review_workbook("model.xlsx")

print(report.summary())                 # dict summary
for issue in report.all_issues:
    if issue.severity >= Severity.ERROR:
        print(issue.code, issue.location, issue.message)

import json
print(json.dumps(report.to_dict(), indent=2, default=str))
```

### Customizing

```python
from fin_model_reviewer import ModelReviewer
from fin_model_reviewer.config import ReviewConfig
from fin_model_reviewer.validation import StructureValidator, ReturnsValidator

config = ReviewConfig(required_sheets=["Inputs", "Model", "Output"], max_plausible_irr=0.6)
reviewer = ModelReviewer(validators=[StructureValidator(), ReturnsValidator()], config=config)
report = reviewer.review_path("model.xlsx")
```

## Web app (FastAPI + Tailwind)

A thin, modular web layer sits on top of the library. Upload a workbook, click
**Run review**, and the findings render in a table.

```
web/
├── app.py                     # FastAPI app factory (+ module-level `app`)
├── api/routes.py              # POST /api/review, GET /api/health
├── services/review_service.py # bridges uploads -> reviewer library (framework-agnostic)
└── templates/index.html       # single-page Tailwind frontend
```

The flow: the browser POSTs the file to `/api/review` → the route delegates to
`ReviewService` → the service writes a temp file and calls the same
`ModelReviewer` used by the CLI → the JSON report is returned and rendered.
The library does the parsing/validation; the web tier only handles HTTP and UI.

### Run it

```bash
pip install -r requirements.txt      # includes fastapi, uvicorn, python-multipart
py run_web.py                        # http://127.0.0.1:8000
# or, with auto-reload:
py -m uvicorn web.app:app --reload
```

### API

```
GET  /              -> the HTML frontend
GET  /api/health    -> {"status": "ok"}
POST /api/review    -> multipart form field `file`; returns the structured report
                       (HTTP 400 with {"error": ...} for bad uploads)
```

## Structured result shape

```json
{
  "workbook_path": "model.xlsx",
  "summary": {
    "passed": false,
    "max_severity": "error",
    "total_issues": 3,
    "counts_by_severity": {"info": 1, "warning": 1, "error": 1},
    "validators_run": 5,
    "validators_failed": 1
  },
  "results": [
    {
      "validator": "returns",
      "passed": false,
      "issues": [
        {
          "code": "RETURNS_IMPLAUSIBLE_IRR",
          "message": "IRR 'Project IRR' = 350 looks implausibly high (> 100%).",
          "severity": "error",
          "location": {"sheet": "Returns", "cell": "B1"},
          "details": {"label": "Project IRR", "value": 350}
        }
      ]
    }
  ]
}
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Notes & limitations

* openpyxl exposes either formulas *or* cached values per load, so the parser
  loads the workbook twice and merges them. Cached values only exist if the file
  was last saved by Excel; files written purely by openpyxl have no cached
  values, which the `consistency` validator reports as "not recalculated".
* The label/value heuristic assumes the common "label, then value to the right"
  layout. Bespoke layouts may need custom keyword config.
* This reviews structure and plausibility; it is not a full Excel formula
  evaluation engine.
