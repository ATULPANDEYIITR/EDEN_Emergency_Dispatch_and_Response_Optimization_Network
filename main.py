"""Compatibility entry point for running EDEN without installing the package."""

if __name__ == "__main__":
    __import__("runpy").run_module("eden", run_name="__main__")
