"""Propose a globally unique CubeGM game ID without modifying a card."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from gamestick_manager.core.fileinfo import FileInfoError, load_fileinfo
from gamestick_manager.core.gamelist import scan_game_lists


class GameIdError(ValueError):
    """Raised when a new global game ID cannot be calculated safely."""


@dataclass(frozen=True, slots=True)
class GameIdProposal:
    """A read-only proposal for the next global game ID."""

    proposed_game_id: int
    highest_existing_game_id: int
    fileinfo_game_id: int
    game_lists_scanned: int
    active_games: int
    warnings: tuple[str, ...]


def propose_next_game_id(root: Path) -> GameIdProposal:
    """Return the highest active game ID plus one when all sources agree."""
    scan = scan_game_lists(root)
    try:
        fileinfo = load_fileinfo(root.resolve() / "cubegm" / "fileinfo")
    except (FileInfoError, OSError) as exc:
        raise GameIdError(f"Could not read CubeGM fileinfo: {exc}") from exc

    if scan.failed_files:
        raise GameIdError(
            f"Could not safely scan all gamelists: {scan.failed_files} file(s) failed"
        )
    if scan.files_read == 0:
        raise GameIdError(f"No gamelist.xml files were found below {root}")
    if scan.duplicate_game_ids:
        duplicate_text = ", ".join(str(value) for value in scan.duplicate_game_ids)
        raise GameIdError(
            f"Duplicate game IDs prevent a safe proposal: {duplicate_text}"
        )
    if scan.max_game_id is None:
        raise GameIdError("No active game with a valid gameid was found")
    if scan.max_game_id != fileinfo.max_game_id:
        raise GameIdError(
            "Highest game ID differs between gamelists "
            f"({scan.max_game_id}) and fileinfo ({fileinfo.max_game_id})"
        )

    proposed_game_id = scan.max_game_id + 1
    return GameIdProposal(
        proposed_game_id=proposed_game_id,
        highest_existing_game_id=scan.max_game_id,
        fileinfo_game_id=fileinfo.max_game_id,
        game_lists_scanned=scan.files_read,
        active_games=scan.active_games,
        warnings=scan.problems,
    )
