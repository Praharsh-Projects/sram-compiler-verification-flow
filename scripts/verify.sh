#!/usr/bin/env bash
set -euo pipefail

for tool in iverilog vvp yosys; do
  if ! command -v "${tool}" >/dev/null 2>&1; then
    echo "missing required EDA tool: ${tool}" >&2
    exit 2
  fi
done

python3 -m sram_compiler_flow verify-matrix --config-dir configs --out-dir build

test -s build/matrix_report.json
test -s build/matrix_report.md

echo "PASS: SRAM generation, simulation, synthesis, and matrix reporting"
