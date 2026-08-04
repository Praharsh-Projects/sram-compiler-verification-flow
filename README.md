# SRAM Compiler Verification Flow

[![Verification](https://github.com/Praharsh-Projects/sram-compiler-verification-flow/actions/workflows/verify.yml/badge.svg)](https://github.com/Praharsh-Projects/sram-compiler-verification-flow/actions/workflows/verify.yml)

A vendor-neutral Python flow for validating small synchronous-SRAM configurations,
generating deterministic SystemVerilog behavioral RTL and self-checking testbenches, and
running simulation and synthesis gates with open-source EDA tools.

The repository focuses on the software structure around a memory compiler: validated input,
repeatable artifact generation, tool orchestration, failure propagation, traceable reports,
containerized setup, and CI. It deliberately excludes foundry and proprietary memory-IP work.

## Flow

```text
TOML memory specification
        |
        v
schema and geometry validation
        |
        +--> behavioral SystemVerilog SRAM
        +--> self-checking SystemVerilog testbench
        +--> Yosys synthesis script
        |
        +--> Icarus Verilog compile + simulation
        +--> Yosys hierarchy + process + memory + check passes
        |
        v
SHA-256 artifact manifest + JSON/Markdown verification reports
```

## Supported configuration contract

- Single-port synchronous SRAM behavioral model
- One-cycle read latency
- Depth from 2 through 65,536 words, including non-power-of-two depths
- Data width from 8 through 1,024 bits in 8-bit increments
- 8-, 16-, 32-, or 64-bit write-mask granularity when it divides the data width
- Guarded addressing so unused encoded addresses cannot alias valid rows

Unsupported fields are rejected rather than ignored. Identifiers, integer types, ranges,
read latency, and mask geometry are checked before any RTL is written.

## Prerequisites

- Python 3.11 or newer
- Icarus Verilog 12 or newer (`iverilog` and `vvp`)
- Yosys 0.40 or newer
- GNU Make for the convenience targets

The exact installed versions are recorded in each generated manifest. A Dockerfile and an
Ubuntu GitHub Actions job install the same categories of tools.

## Setup and verification

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
make verify
```

`make verify` runs Ruff, the Python test suite with a coverage gate, then compiles, simulates,
and synthesizes every configuration in `configs/`.

### Verified snapshot

The checked source state passes 26 Python tests at 93.38% branch-aware coverage. The bundled
16 x 8, 64 x 16, and 96 x 32 configurations pass 19 generated behavioral checks in total and
three Yosys hierarchy/process/memory/structural-check gates. Re-run `make verify` to regenerate
the evidence for the current source and installed tool versions.

To generate without invoking EDA tools:

```bash
sram-flow generate --spec configs/sram_64x16.toml --out-dir build
```

To verify one configuration:

```bash
sram-flow verify --spec configs/sram_64x16.toml --out-dir build
```

To reproduce the container route:

```bash
docker build -t sram-compiler-verification-flow .
docker run --rm sram-compiler-verification-flow
```

## Configuration example

```toml
[macro]
name = "sram_64x16"
depth = 64
width = 16
read_latency = 1
write_mask_granularity = 8
```

## Generated evidence

For each configuration, the flow writes:

- `<name>.sv`: generated behavioral SRAM RTL
- `tb_<name>.sv`: generated self-checking testbench
- `synth.ys`: Yosys command file
- `simulation.log` and `synthesis.log`: captured tool output
- `netlist.json`: Yosys JSON netlist
- `manifest.json`: validated geometry, tool versions, gate results, and SHA-256 hashes
- `verification.md`: human-readable result and evidence boundary

The matrix command also writes `matrix_report.json` and `matrix_report.md`.

## Testbench behavior

Generated testbenches check first, middle, and last rows; row isolation; masked writes; output
hold while chip select is inactive; and, for non-power-of-two memories, an out-of-range address
guard. A missing pass marker or mismatched check count fails the Python orchestration layer.

## Repository structure

```text
configs/                    reviewed memory configurations
src/sram_compiler_flow/     parser, generator, orchestration, CLI
tests/                      unit and executable integration tests
scripts/verify.sh           fail-closed local/CI entry point
docs/                       architecture, traceability, limitations
.github/workflows/          build and verification automation
```

See [Architecture](docs/architecture.md), [Requirements Traceability](docs/traceability.md),
and [Scope and Limitations](docs/limitations.md) for design decisions and claim boundaries.

## Safe interpretation

Successful verification supports saying that this repository:

- validates declarative SRAM configurations and generates deterministic behavioral RTL;
- automates open-source SystemVerilog simulation and structural synthesis checks;
- tests mask, address-boundary, row-isolation, and synchronous-read behavior; and
- emits hash-linked JSON and Markdown evidence in local and CI workflows.

It does not support claims of commercial memory-compiler development, transistor-level memory
design, PDK access, liberty/LEF characterization, STA, DFT, formal equivalence, place-and-route,
physical verification, tape-out, silicon validation, or production semiconductor deployment.

## License

MIT
