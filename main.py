"""Compatibility entry point for running EDEN without installing the package."""

from eden.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
