"""Artifact generation and open-source EDA verification orchestration."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .generator import render_rtl, render_testbench
from .spec import MemorySpec, load_spec

_PASS_PATTERN = re.compile(r"TB_PASS\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s+checks=(?P<checks>\d+)")


class VerificationError(RuntimeError):
    """Raised when an external verification gate fails."""


@dataclass(frozen=True, slots=True)
class GeneratedArtifacts:
    directory: Path
    rtl: Path
    testbench: Path
    synthesis_script: Path
    expected_checks: int


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65_536), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8", newline="\n")


def generate_artifacts(spec: MemorySpec, output_root: str | Path) -> GeneratedArtifacts:
    """Generate deterministic RTL, testbench, and synthesis instructions."""

    directory = Path(output_root) / spec.name
    directory.mkdir(parents=True, exist_ok=True)
    rtl = directory / f"{spec.name}.sv"
    testbench = directory / f"tb_{spec.name}.sv"
    synthesis_script = directory / "synth.ys"
    testbench_text, expected_checks = render_testbench(spec)
    _write_text(rtl, render_rtl(spec))
    _write_text(testbench, testbench_text)
    _write_text(
        synthesis_script,
        "\n".join(
            [
                f"read_verilog -sv {rtl.name}",
                f"hierarchy -check -top {spec.name}",
                "proc",
                "memory -nomap",
                "opt",
                "check -assert",
                "stat",
                "write_json netlist.json",
                "",
            ]
        ),
    )
    return GeneratedArtifacts(directory, rtl, testbench, synthesis_script, expected_checks)


def _require_tool(name: str) -> str:
    executable = shutil.which(name)
    if executable is None:
        raise VerificationError(f"required tool is not available on PATH: {name}")
    return executable


def _run(command: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(
        list(command),
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
        timeout=120,
    )
    if completed.returncode:
        rendered = " ".join(command)
        raise VerificationError(
            f"command failed ({completed.returncode}): {rendered}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return completed


def _tool_version(executable: str, flag: str) -> str:
    completed = _run([executable, flag], Path.cwd())
    output = (completed.stdout + completed.stderr).strip().splitlines()
    return output[0] if output else "version unavailable"


def _netlist_counts(netlist_path: Path, module_name: str) -> tuple[int, int]:
    try:
        netlist = json.loads(netlist_path.read_text(encoding="utf-8"))
        module = netlist["modules"][module_name]
        cells = module.get("cells", {})
        memory_cells = sum(
            1
            for cell in cells.values()
            if isinstance(cell, dict) and str(cell.get("type", "")).startswith("$mem")
        )
        return len(cells), memory_cells
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise VerificationError(f"cannot inspect synthesized netlist: {exc}") from exc


def verify_spec(spec_path: str | Path, output_root: str | Path) -> dict[str, Any]:
    """Generate one configuration, simulate it, synthesize it, and record evidence."""

    spec_source = Path(spec_path).resolve()
    spec = load_spec(spec_source)
    artifacts = generate_artifacts(spec, output_root)
    iverilog = _require_tool("iverilog")
    vvp = _require_tool("vvp")
    yosys = _require_tool("yosys")

    simulation_binary = artifacts.directory / "simulation.out"
    compile_result = _run(
        [
            iverilog,
            "-g2012",
            "-Wall",
            "-s",
            f"tb_{spec.name}",
            "-o",
            simulation_binary.name,
            artifacts.rtl.name,
            artifacts.testbench.name,
        ],
        artifacts.directory,
    )
    simulation_result = _run([vvp, simulation_binary.name], artifacts.directory)
    match = _PASS_PATTERN.search(simulation_result.stdout)
    if match is None or match.group("name") != spec.name:
        raise VerificationError("simulation completed without the expected TB_PASS marker")
    actual_checks = int(match.group("checks"))
    if actual_checks != artifacts.expected_checks:
        raise VerificationError(
            f"simulation reported {actual_checks} checks; expected {artifacts.expected_checks}"
        )

    synthesis_result = _run([yosys, "-s", artifacts.synthesis_script.name], artifacts.directory)
    netlist_path = artifacts.directory / "netlist.json"
    if not netlist_path.is_file():
        raise VerificationError("Yosys completed without writing netlist.json")
    cell_count, memory_count = _netlist_counts(netlist_path, spec.name)

    _write_text(
        artifacts.directory / "simulation.log",
        compile_result.stdout
        + compile_result.stderr
        + simulation_result.stdout
        + simulation_result.stderr,
    )
    _write_text(
        artifacts.directory / "synthesis.log",
        synthesis_result.stdout + synthesis_result.stderr,
    )

    result: dict[str, Any] = {
        "schema_version": 1,
        "configuration": spec.as_dict(),
        "derived": {
            "address_width": spec.address_width,
            "mask_lanes": spec.mask_lanes,
            "capacity_bits": spec.capacity_bits,
        },
        "source": {"path": spec_source.name, "sha256": _sha256(spec_source)},
        "simulation": {"status": "passed", "checks": actual_checks},
        "synthesis": {
            "status": "passed",
            "cell_count": cell_count,
            "memory_cell_count": memory_count,
        },
        "tools": {
            "iverilog": _tool_version(iverilog, "-V"),
            "yosys": _tool_version(yosys, "-V"),
        },
        "artifacts": {
            artifacts.rtl.name: _sha256(artifacts.rtl),
            artifacts.testbench.name: _sha256(artifacts.testbench),
            "netlist.json": _sha256(netlist_path),
        },
    }
    manifest = artifacts.directory / "manifest.json"
    _write_text(manifest, json.dumps(result, indent=2, sort_keys=True) + "\n")
    _write_text(artifacts.directory / "verification.md", render_verification_markdown(result))
    return result


def render_verification_markdown(result: dict[str, Any]) -> str:
    config = result["configuration"]
    derived = result["derived"]
    simulation = result["simulation"]
    synthesis = result["synthesis"]
    return f"""# Verification: {config['name']}

- Configuration: {config['depth']} rows x {config['width']} bits
- Address width: {derived['address_width']} bits
- Write-mask lanes: {derived['mask_lanes']}
- Simulation: {simulation['status']} ({simulation['checks']} self-checks)
- Synthesis/check: {synthesis['status']} ({synthesis['cell_count']} cells in JSON netlist)

The result covers the generated behavioral RTL and self-checking testbench only. It is not
silicon timing, power, area, DFT, foundry-rule, or physical-verification evidence.
"""


def verify_matrix(config_dir: str | Path, output_root: str | Path) -> dict[str, Any]:
    """Verify every TOML configuration in lexical order and summarize the matrix."""

    config_paths = sorted(Path(config_dir).glob("*.toml"))
    if not config_paths:
        raise VerificationError(f"no TOML configurations found in {config_dir}")
    results = [verify_spec(path, output_root) for path in config_paths]
    summary = {
        "schema_version": 1,
        "status": "passed",
        "configurations": len(results),
        "simulation_checks": sum(item["simulation"]["checks"] for item in results),
        "simulation_gates": len(results),
        "synthesis_gates": len(results),
        "results": results,
    }
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    _write_text(root / "matrix_report.json", json.dumps(summary, indent=2, sort_keys=True) + "\n")
    rows = [
        "| Configuration | Shape | Simulation checks | Synthesis cells |",
        "|---|---:|---:|---:|",
    ]
    for item in results:
        config = item["configuration"]
        rows.append(
            f"| {config['name']} | {config['depth']} x {config['width']} | "
            f"{item['simulation']['checks']} | {item['synthesis']['cell_count']} |"
        )
    markdown = "\n".join(
        [
            "# Verification Matrix",
            "",
            f"Status: **passed** across {len(results)} configurations.",
            "",
            *rows,
            "",
            f"Total self-checks: {summary['simulation_checks']}",
            "",
            "Each configuration passed Icarus Verilog simulation and a Yosys synthesis/check gate.",
            "Results are behavioral and structural tool evidence, not silicon qualification.",
            "",
        ]
    )
    _write_text(root / "matrix_report.md", markdown)
    return summary
