"""Parsing layer: Excel (openpyxl) -> domain objects.

This is the *only* layer that imports openpyxl. Everything downstream works
purely against :mod:`fin_model_reviewer.domain` objects.
"""

from .workbook_parser import WorkbookParser, ParsingError

__all__ = ["WorkbookParser", "ParsingError"]
