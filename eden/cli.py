"""Command-line interface for EDEN dispatch planning."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from . import __version__
from .diagnostics import analyze_scenario
from .dispatch import plan_dispatch
from .io import load_scenario

DEFAULT_SCENARIO = Path(__file__).resolve().parent / "data" / "demo_scenario.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eden",
        description="Plan emergency response unit assignments from a JSON scenario.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("demo", help="run the bundled demonstration scenario")
    plan_parser = subparsers.add_parser("plan", help="plan assignments from a JSON file")
    plan_parser.add_argument("--input", required=True, type=Path, help="scenario JSON file")
    validate_parser = subparsers.add_parser(
        "validate",
        help="check scenario structure and static per-incident unit eligibility",
    )
    validate_parser.add_argument(
        "--input", required=True, type=Path, help="scenario JSON file"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    log_level = os.environ.get("EDEN_LOG_LEVEL", "WARNING").upper()
    if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
        print("EDEN_LOG_LEVEL must be CRITICAL, ERROR, WARNING, INFO, or DEBUG", file=sys.stderr)
        return 2
    logging.basicConfig(level=getattr(logging, log_level), format="%(levelname)s: %(message)s")

    parser = build_parser()
    args = parser.parse_args(argv)
    scenario_path = args.input if args.command in {"plan", "validate"} else DEFAULT_SCENARIO

    try:
        incidents, units = load_scenario(scenario_path)
        if args.command == "validate":
            result = analyze_scenario(incidents, units).to_dict()
        else:
            result = plan_dispatch(incidents, units).to_dict()
    except (OSError, ValueError, TypeError) as exc:
        logging.error("dispatch planning failed: %s", exc)
        return 2

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
