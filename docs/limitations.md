# Scope and Limitations

## Included

- Software architecture for a small configuration-to-artifact flow
- Strict TOML parsing and geometry validation
- Deterministic behavioral SystemVerilog generation
- Self-checking simulation with Icarus Verilog
- Structural synthesis/check automation with Yosys
- Python unit and integration tests
- Bash, Docker, Make, Git, and GitHub Actions workflows
- Hash-linked manifests and human-readable reports

## Excluded

- Proprietary or employer memory IP
- PDKs, SPICE models, bitcell arrays, sense amplifiers, or transistor-level design
- Liberty, LEF, GDSII, SDF, or production macro collateral
- Timing, power, area, process-corner, electromigration, or signal-integrity characterization
- DFT/BIST insertion, formal verification, STA, place-and-route, LVS, or DRC
- Tape-out, foundry submission, silicon bring-up, yield, or lab measurements
- Commercial EDA tools and license-server integration
- Multi-port, dual-clock, ECC, redundancy-repair, low-power, or retention modes

## Evidence interpretation

Icarus Verilog demonstrates the generated behavioral semantics for the checked configurations.
Yosys demonstrates that the generated source can be elaborated, lowered, checked, and serialized
by that open-source tool version. Neither result predicts manufacturability or silicon behavior.

All bundled configurations are project-owned examples. They contain no customer data, foundry
rules, proprietary circuits, or confidential interface contracts.
