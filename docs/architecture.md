# Architecture

## Design objective

The flow separates policy, artifact generation, and tool execution so a configuration can fail
before an EDA command runs and a tool failure cannot be reported as a successful compilation.

## Components

### Specification model

`spec.py` reads TOML with the Python standard library and constructs an immutable `MemorySpec`.
The constructor owns all geometry constraints. Unknown fields are rejected to prevent a caller
from believing an unsupported option affected generated RTL.

### Generator

`generator.py` is a pure transformation from a validated specification to SystemVerilog text.
It emits:

- a single-port synchronous behavioral memory;
- byte- or word-lane write-mask behavior;
- a guard for unused addresses in non-power-of-two geometries; and
- a self-checking testbench with a configuration-specific expected check count.

Because generation is side-effect free, identical inputs produce identical source artifacts.

### Verification pipeline

`pipeline.py` writes the source artifacts, invokes Icarus Verilog and Yosys as bounded
subprocesses, captures their output, and refuses success unless:

1. RTL and testbench compilation exits zero;
2. simulation exits zero and prints the expected named pass marker and check count;
3. Yosys resolves the requested top module;
4. process lowering and memory collection complete without mapping the memory to flip-flops;
5. `check -assert` passes; and
6. a parseable JSON netlist is written for the expected module.

It then writes SHA-256 hashes for input and generated artifacts. These hashes establish which
files were checked; they are not cryptographic signing or supply-chain attestation.

### Command-line interface

`cli.py` provides separate `generate`, `verify`, and `verify-matrix` commands. Input and tool
errors use exit code 2 and a concise stderr message. The shell entry point checks that all EDA
executables exist before the matrix begins.

## Failure behavior

- Invalid or unknown configuration data stops generation.
- Missing tools stop verification instead of silently skipping a gate.
- Non-zero subprocess results retain stdout and stderr in the raised error.
- Missing simulation pass markers, wrong check counts, absent netlists, and malformed netlists
  all fail verification.
- The matrix stops at the first failed configuration; it does not produce a passing aggregate.

## Trade-offs

The generated module uses a portable behavioral memory and sequential mask loop. That keeps the
output inspectable across Icarus Verilog and Yosys, but it is not a foundry macro or a substitute
for characterized SRAM IP. The flow keeps generated logs and netlists out of version control;
CI uploads the small reports and manifests as run artifacts.
