"""A unified yet modular Python library for discrete and state-change events."""

__version__ = "0.8.0"

from .core.exceptions import PyventusException, PyventusImportException

__all__ = [
    "PyventusException",
    "PyventusImportException",
]
