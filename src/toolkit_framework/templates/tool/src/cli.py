"""Standalone CLI for tool-{{name}}.

Run via ``python -m src.cli`` from a checkout, or via the ``{{name}}`` console
script once the package is installed.
"""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="{{name}}",
        description="{{description}}",
    )
    parser.add_argument(
        "--version", action="store_true", help="Print the tool version and exit."
    )
    args = parser.parse_args(argv)
    if args.version:
        print("{{version}}")
        return 0
    print("Hello from tool-{{name}}!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
