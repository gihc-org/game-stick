"""Command-line entry point for GameStick ROM Manager."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from gamestick_manager import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(
        prog="gamestick-manager",
        description="Safely import PlayStation PBP games to a GameStick SD card.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the application entry point."""
    build_parser().parse_args(argv)
    print("GameStick ROM Manager is ready for development.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
