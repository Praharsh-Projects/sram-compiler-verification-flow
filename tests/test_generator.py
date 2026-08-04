from sram_compiler_flow.generator import render_rtl, render_testbench
from sram_compiler_flow.spec import MemorySpec


def spec(depth: int = 64, width: int = 16) -> MemorySpec:
    return MemorySpec("generated_ram", depth, width, 1, 8)


def test_rtl_is_deterministic_and_contains_guarded_masked_write() -> None:
    memory = spec()
    first = render_rtl(memory)
    assert first == render_rtl(memory)
    assert "if (cs && addr < DEPTH)" in first
    assert "lane*MASK_GRANULARITY +: MASK_GRANULARITY" in first
    assert "module generated_ram" in first


def test_testbench_covers_masking_hold_and_rows() -> None:
    text, checks = render_testbench(spec())
    assert checks == 6
    assert '"write_mask"' in text
    assert '"row_isolation"' in text
    assert "output_hold" in text
    assert "TB_PASS generated_ram checks=%0d" in text
    assert "range_guard" not in text


def test_non_power_of_two_depth_adds_range_guard() -> None:
    text, checks = render_testbench(spec(depth=96, width=32))
    assert checks == 7
    assert "7'd127" in text
    assert '"range_guard"' in text
