from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from sram_compiler_flow.cli import main
from sram_compiler_flow.pipeline import (
    VerificationError,
    generate_artifacts,
    render_verification_markdown,
    verify_matrix,
    verify_spec,
)
from sram_compiler_flow.spec import MemorySpec

ROOT = Path(__file__).resolve().parents[1]
HAS_EDA_TOOLS = all(shutil.which(tool) for tool in ("iverilog", "vvp", "yosys"))


def test_generate_artifacts_writes_expected_files(tmp_path: Path) -> None:
    spec = MemorySpec("unit_ram", 16, 8, 1, 8)
    artifacts = generate_artifacts(spec, tmp_path)
    assert artifacts.expected_checks == 6
    assert artifacts.rtl.read_text(encoding="utf-8").startswith("// Generated")
    assert "hierarchy -check -top unit_ram" in artifacts.synthesis_script.read_text(
        encoding="utf-8"
    )


@pytest.mark.skipif(not HAS_EDA_TOOLS, reason="open-source EDA tools are unavailable")
def test_verify_spec_runs_simulation_and_synthesis(tmp_path: Path) -> None:
    result = verify_spec(ROOT / "configs" / "sram_16x8.toml", tmp_path)
    assert result["simulation"] == {"status": "passed", "checks": 6}
    assert result["synthesis"]["status"] == "passed"
    assert result["synthesis"]["cell_count"] > 0
    assert result["synthesis"]["memory_cell_count"] == 1
    manifest = json.loads((tmp_path / "sram_16x8" / "manifest.json").read_text())
    assert manifest["artifacts"]["sram_16x8.sv"]


@pytest.mark.skipif(not HAS_EDA_TOOLS, reason="open-source EDA tools are unavailable")
def test_verify_matrix_aggregates_all_configs(tmp_path: Path) -> None:
    result = verify_matrix(ROOT / "configs", tmp_path)
    assert result["status"] == "passed"
    assert result["configurations"] == 3
    assert result["simulation_checks"] == 19
    assert result["simulation_gates"] == result["synthesis_gates"] == 3
    assert (tmp_path / "matrix_report.md").is_file()


def test_verify_matrix_rejects_empty_directory(tmp_path: Path) -> None:
    with pytest.raises(VerificationError, match="no TOML"):
        verify_matrix(tmp_path, tmp_path / "out")


def test_markdown_states_evidence_boundary() -> None:
    result = {
        "configuration": {"name": "ram", "depth": 8, "width": 8},
        "derived": {"address_width": 3, "mask_lanes": 1},
        "simulation": {"status": "passed", "checks": 6},
        "synthesis": {"status": "passed", "cell_count": 12},
    }
    report = render_verification_markdown(result)
    assert "silicon timing" in report
    assert "6 self-checks" in report


def test_cli_generate_and_input_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(
            [
                "generate",
                "--spec",
                str(ROOT / "configs" / "sram_16x8.toml"),
                "--out-dir",
                str(tmp_path),
            ]
        )
        == 0
    )
    assert "sram_16x8" in capsys.readouterr().out
    assert main(["generate", "--spec", str(tmp_path / "missing.toml")]) == 2
    assert "does not exist" in capsys.readouterr().err


@pytest.mark.skipif(not HAS_EDA_TOOLS, reason="open-source EDA tools are unavailable")
def test_cli_verify_and_matrix(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(
            [
                "verify",
                "--spec",
                str(ROOT / "configs" / "sram_16x8.toml"),
                "--out-dir",
                str(tmp_path / "one"),
            ]
        )
        == 0
    )
    assert '"status": "passed"' in capsys.readouterr().out
    assert (
        main(
            [
                "verify-matrix",
                "--config-dir",
                str(ROOT / "configs"),
                "--out-dir",
                str(tmp_path / "matrix"),
            ]
        )
        == 0
    )
    assert '"configurations": 3' in capsys.readouterr().out
