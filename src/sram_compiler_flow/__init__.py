"""SRAM compiler and verification flow."""

from .spec import MemorySpec, SpecError, load_spec

__all__ = ["MemorySpec", "SpecError", "load_spec"]
__version__ = "1.0.0"
