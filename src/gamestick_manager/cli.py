"""Command-line interface for GameStick ROM Manager."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from gamestick_manager import __version__
from gamestick_manager.core import (
    CardAnalysis,
    CardValidationError,
    GameListError,
    MountTableError,
    analyze_card,
    discover_cards,
)
from gamestick_manager.core.fileinfo import FileInfoError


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
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    scan = commands.add_parser(
        "scan",
        help="inspect a mounted GameStick card without modifying it",
    )
    scan.add_argument(
        "path",
        nargs="?",
        type=Path,
        help="card root; when omitted, mounted cards are discovered",
    )
    return parser


def _format_bytes(value: int) -> str:
    units = ("B", "KiB", "MiB", "GiB", "TiB")
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.1f} {unit}"
        amount /= 1024
    raise AssertionError("unreachable")


def _render_card(analysis: CardAnalysis) -> str:
    mount = analysis.mount
    read_only = (
        "unknown"
        if analysis.read_only is None
        else ("yes" if analysis.read_only else "no")
    )
    lines = [
        f"Card: {analysis.paths.root}",
        f"Mountpoint: {mount.mount_point if mount else 'unknown'}",
        f"Filesystem: {mount.fs_type if mount else 'unknown'}",
        f"Read-only: {read_only}",
        f"Writable for import: {'yes' if analysis.writable else 'no'}",
        (
            f"Space: {_format_bytes(analysis.free_bytes)} free "
            f"of {_format_bytes(analysis.total_bytes)}"
        ),
        f"PSX games: {len(analysis.psx_games)}",
        f"Highest game ID: {analysis.max_game_id or 'unknown'}",
        f"Game lists scanned: {analysis.gamelist_scan.files_read}",
        f"All active games: {analysis.gamelist_scan.active_games}",
        f"Fileinfo values: {len(analysis.fileinfo.values)}",
    ]

    if analysis.psx_games:
        lines.append("")
        lines.append("PSX titles:")
        for game in analysis.psx_games:
            label = game.title or game.path or "(untitled)"
            lines.append(f"  {game.game_id or '?':>6}  {label}")

    if analysis.warnings:
        lines.append("")
        lines.append("Warnings:")
        lines.extend(f"  - {warning}" for warning in analysis.warnings)

    return "\n".join(lines)


def _scan(path: Path | None) -> int:
    analyses = (analyze_card(path),) if path is not None else discover_cards()

    if not analyses:
        print("No mounted GameStick card was found.", file=sys.stderr)
        return 1

    for index, analysis in enumerate(analyses):
        if index:
            print()
        print(_render_card(analysis))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the application entry point."""
    args = build_parser().parse_args(argv)
    if args.command is None:
        build_parser().print_help()
        return 0
    if args.command == "scan":
        try:
            return _scan(args.path)
        except (
            CardValidationError,
            FileInfoError,
            GameListError,
            MountTableError,
            OSError,
        ) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    raise AssertionError(f"Unhandled command: {args.command}")
