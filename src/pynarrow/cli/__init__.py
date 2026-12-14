"""Command-line entry point."""

import argparse
from importlib.metadata import version


def main() -> None:
    parser = argparse.ArgumentParser(prog="pynarrow", description="PyNarrow 开发原型")
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {version('pynarrow')}"
    )
    parser.parse_args()
    parser.print_help()
