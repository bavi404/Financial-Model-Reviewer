"""Reporting layer: render a :class:`ReviewReport` for humans or machines."""

from .reporter import to_json, to_text

__all__ = ["to_json", "to_text"]
