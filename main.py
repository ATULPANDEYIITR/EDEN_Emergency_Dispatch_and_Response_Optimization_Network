"""Compatibility entry point for running EDEN without installing the package."""

import runpy


if __name__ == "__main__":
    runpy.run_module("eden", run_name="__main__")
