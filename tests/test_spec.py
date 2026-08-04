from pathlib import Path

import pytest

from sram_compiler_flow.spec import MemorySpec, SpecError, load_spec


def write_spec(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    return path


def test_loads_valid_spec_and_derives_geometry(tmp_path: Path) -> None:
    path = write_spec(
        tmp_path / "memory.toml",
        """[macro]
name = "cache_ram"
depth = 96
width = 32
read_latency = 1
write_mask_granularity = 8
""",
    )
    spec = load_spec(path)
    assert spec.address_width == 7
    assert spec.mask_lanes == 4
    assert spec.capacity_bits == 3072
    assert spec.as_dict()["name"] == "cache_ram"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"name": "3bad"}, "identifier"),
        ({"depth": 1}, "depth"),
        ({"depth": 65_537}, "depth"),
        ({"width": 7}, "width"),
        ({"width": 12}, "width"),
        ({"read_latency": 2}, "one-cycle"),
        ({"write_mask_granularity": 7}, "granularity"),
        ({"width": 24, "write_mask_granularity": 16}, "divisible"),
    ],
)
def test_memory_spec_rejects_unsupported_geometry(
    kwargs: dict[str, int | str], message: str
) -> None:
    values: dict[str, int | str] = {
        "name": "ram",
        "depth": 16,
        "width": 16,
        "read_latency": 1,
        "write_mask_granularity": 8,
    }
    values.update(kwargs)
    with pytest.raises(SpecError, match=message):
        MemorySpec(**values)  # type: ignore[arg-type]


def test_load_spec_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(SpecError, match="does not exist"):
        load_spec(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("name = 'ram'\n", r"\[macro\]"),
        ("[macro]\nname='ram'\n", "missing macro fields"),
        (
            """[macro]
name='ram'
depth=16
width=8
read_latency=1
write_mask_granularity=8
vendor='none'
""",
            "unknown macro fields",
        ),
        (
            """[macro]
name=5
depth=16
width=8
read_latency=1
write_mask_granularity=8
""",
            "name must be a string",
        ),
        (
            """[macro]
name='ram'
depth=true
width=8
read_latency=1
write_mask_granularity=8
""",
            "depth must be an integer",
        ),
        ("[macro\n", "cannot read specification"),
    ],
)
def test_load_spec_rejects_malformed_documents(tmp_path: Path, body: str, message: str) -> None:
    path = write_spec(tmp_path / "bad.toml", body)
    with pytest.raises(SpecError, match=message):
        load_spec(path)
