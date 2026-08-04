"""Memory-configuration parsing and validation."""

from __future__ import annotations

import re
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REQUIRED_FIELDS = {
    "name",
    "depth",
    "width",
    "read_latency",
    "write_mask_granularity",
}


class SpecError(ValueError):
    """Raised when a memory configuration cannot be compiled safely."""


@dataclass(frozen=True, slots=True)
class MemorySpec:
    """Validated single-port synchronous SRAM configuration."""

    name: str
    depth: int
    width: int
    read_latency: int
    write_mask_granularity: int

    def __post_init__(self) -> None:
        if not _NAME_PATTERN.fullmatch(self.name):
            raise SpecError("macro.name must be a valid SystemVerilog identifier")
        if not 2 <= self.depth <= 65_536:
            raise SpecError("macro.depth must be between 2 and 65536")
        if not 8 <= self.width <= 1_024 or self.width % 8:
            raise SpecError("macro.width must be an 8-bit multiple between 8 and 1024")
        if self.read_latency != 1:
            raise SpecError("only one-cycle synchronous reads are supported")
        if self.write_mask_granularity not in {8, 16, 32, 64}:
            raise SpecError("write-mask granularity must be 8, 16, 32, or 64 bits")
        if self.width % self.write_mask_granularity:
            raise SpecError("macro.width must be divisible by write-mask granularity")

    @property
    def address_width(self) -> int:
        return (self.depth - 1).bit_length()

    @property
    def mask_lanes(self) -> int:
        return self.width // self.write_mask_granularity

    @property
    def capacity_bits(self) -> int:
        return self.depth * self.width

    def as_dict(self) -> dict[str, int | str]:
        return asdict(self)


def _require_integer(macro: dict[str, Any], field: str) -> int:
    value = macro[field]
    if isinstance(value, bool) or not isinstance(value, int):
        raise SpecError(f"macro.{field} must be an integer")
    return value


def load_spec(path: str | Path) -> MemorySpec:
    """Load and fully validate a TOML memory specification."""

    spec_path = Path(path)
    try:
        raw = tomllib.loads(spec_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SpecError(f"specification does not exist: {spec_path}") from exc
    except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise SpecError(f"cannot read specification {spec_path}: {exc}") from exc

    macro = raw.get("macro")
    if not isinstance(macro, dict):
        raise SpecError("specification must contain a [macro] table")

    missing = sorted(_REQUIRED_FIELDS - macro.keys())
    unknown = sorted(macro.keys() - _REQUIRED_FIELDS)
    if missing:
        raise SpecError(f"missing macro fields: {', '.join(missing)}")
    if unknown:
        raise SpecError(f"unknown macro fields: {', '.join(unknown)}")
    if not isinstance(macro["name"], str):
        raise SpecError("macro.name must be a string")

    return MemorySpec(
        name=macro["name"],
        depth=_require_integer(macro, "depth"),
        width=_require_integer(macro, "width"),
        read_latency=_require_integer(macro, "read_latency"),
        write_mask_granularity=_require_integer(macro, "write_mask_granularity"),
    )
