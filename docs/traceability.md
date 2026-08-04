# Requirements Traceability

| Requirement | Behavior | Verification evidence |
|---|---|---|
| REQ-CFG-001 | Reject missing and unknown specification fields | `test_load_spec_rejects_malformed_documents` |
| REQ-CFG-002 | Reject invalid identifiers, ranges, types, latency, and mask geometry | `test_memory_spec_rejects_unsupported_geometry`, parser tests |
| REQ-GEN-001 | Generate deterministic single-port synchronous SRAM RTL | `test_rtl_is_deterministic_and_contains_guarded_masked_write`, matrix simulation |
| REQ-GEN-002 | Generate configuration-specific self-checking testbenches | generator tests, `TB_PASS` count validation |
| REQ-FUN-001 | Preserve first, middle, and last-row data | generated simulation checks |
| REQ-FUN-002 | Apply write masks at the configured lane width | generated `write_mask` simulation check |
| REQ-FUN-003 | Isolate rows and hold output while inactive | generated `row_isolation` and `output_hold` checks |
| REQ-FUN-004 | Guard unused addresses for non-power-of-two depths | `test_non_power_of_two_depth_adds_range_guard`, `range_guard` simulation check |
| REQ-EDA-001 | Compile and execute generated SystemVerilog | Icarus Verilog gate and captured `simulation.log` |
| REQ-EDA-002 | Resolve, lower, structurally check, and serialize generated RTL | Yosys gate, `check -assert`, `netlist.json` |
| REQ-EVD-001 | Record geometry, tools, results, and artifact hashes | per-configuration `manifest.json` tests and CI artifacts |
| REQ-CI-001 | Run lint, tests, simulation, synthesis, and environment checks on changes | `.github/workflows/verify.yml` |

The table maps project-defined requirements to executable or inspectable evidence. It does not
claim compliance with an external semiconductor, safety, or quality-management standard.
