"""Command-line interface for the financial model reviewer.

Usage:
    python -m fin_model_reviewer <workbook.xlsx> [--json] [--require SHEET ...]

Exit codes:
    0  review passed (no ERROR/CRITICAL issues)
    1  review found ERROR/CRITICAL issues
    2  the workbook could not be parsed
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .config import ReviewConfig
from .parsing import ParsingError
from .reporting import to_json, to_text
from .reviewer import ModelReviewer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fin_model_reviewer",
        description="Parse and review an Excel-based financial model.",
    )
    parser.add_argument("workbook", help="Path to the .xlsx workbook to review.")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the structured result as JSON instead of text.",
    )
    parser.add_argument(
        "--require",
        nargs="*",
        metavar="SHEET",
        help="Override the list of required sheet names.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    config = ReviewConfig()
    if args.require is not None:
        config.required_sheets = args.require

    try:
        report = ModelReviewer(config=config).review_path(args.workbook)
    except ParsingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    output = to_json(report) if args.json else to_text(report)
    print(output)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
