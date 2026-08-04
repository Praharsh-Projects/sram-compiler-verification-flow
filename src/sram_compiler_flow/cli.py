"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from .pipeline import VerificationError, generate_artifacts, verify_matrix, verify_spec
from .spec import SpecError, load_spec


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sram-flow",
        description="Generate and verify vendor-neutral synchronous SRAM behavioral RTL.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate", help="validate one spec and generate artifacts")
    generate.add_argument("--spec", required=True, type=Path)
    generate.add_argument("--out-dir", default=Path("build"), type=Path)

    verify = subparsers.add_parser("verify", help="generate, simulate, and synthesize one spec")
    verify.add_argument("--spec", required=True, type=Path)
    verify.add_argument("--out-dir", default=Path("build"), type=Path)

    matrix = subparsers.add_parser("verify-matrix", help="verify all TOML specs in a directory")
    matrix.add_argument("--config-dir", default=Path("configs"), type=Path)
    matrix.add_argument("--out-dir", default=Path("build"), type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "generate":
            spec = load_spec(args.spec)
            artifacts = generate_artifacts(spec, args.out_dir)
            print(artifacts.directory)
            return 0
        if args.command == "verify":
            result = verify_spec(args.spec, args.out_dir)
            print(json.dumps({"name": result["configuration"]["name"], "status": "passed"}))
            return 0
        result = verify_matrix(args.config_dir, args.out_dir)
        print(
            json.dumps(
                {
                    "status": result["status"],
                    "configurations": result["configurations"],
                    "simulation_checks": result["simulation_checks"],
                }
            )
        )
        return 0
    except (SpecError, VerificationError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
