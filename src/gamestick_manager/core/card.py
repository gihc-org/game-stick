"""Read-only analysis of a CubeGM GameStick SD card."""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from gamestick_manager.core.fileinfo import FileInfo, load_fileinfo
from gamestick_manager.core.gamelist import (
    GameEntry,
    GameListScan,
    load_gamelist,
    scan_game_lists,
)
from gamestick_manager.core.mounts import (
    MountInfo,
    discover_card_roots,
    find_mount_for_path,
    read_mounts,
)

LOW_SPACE_THRESHOLD = 64 * 1024 * 1024


class CardValidationError(ValueError):
    """Raised when a directory is not a supported GameStick card."""


@dataclass(frozen=True, slots=True)
class CardPaths:
    """Important paths within a CubeGM card."""

    root: Path
    psx_dir: Path
    gamelist: Path
    images_dir: Path
    cubegm_dir: Path
    fileinfo: Path

    @classmethod
    def from_root(cls, root: Path) -> CardPaths:
        """Validate and return the expected paths below ``root``."""
        resolved_root = root.expanduser().resolve()
        paths = cls(
            root=resolved_root,
            psx_dir=resolved_root / "roms" / "psx",
            gamelist=resolved_root / "roms" / "psx" / "gamelist.xml",
            images_dir=resolved_root / "roms" / "psx" / "images",
            cubegm_dir=resolved_root / "cubegm",
            fileinfo=resolved_root / "cubegm" / "fileinfo",
        )
        missing = [
            str(path) for path in (paths.gamelist, paths.fileinfo) if not path.is_file()
        ]
        if missing:
            joined = ", ".join(missing)
            raise CardValidationError(f"Missing required CubeGM file(s): {joined}")
        return paths


@dataclass(frozen=True, slots=True)
class CardAnalysis:
    """Read-only snapshot of one CubeGM card."""

    paths: CardPaths
    mount: MountInfo | None
    total_bytes: int
    free_bytes: int
    writable: bool
    psx_games: tuple[GameEntry, ...]
    gamelist_scan: GameListScan
    fileinfo: FileInfo
    warnings: tuple[str, ...]

    @property
    def read_only(self) -> bool | None:
        """Return the mount's read-only flag, or None when unknown."""
        if self.mount is None:
            return None
        return self.mount.read_only

    @property
    def max_game_id(self) -> int | None:
        """Return the highest game ID found in all active gamelists."""
        return self.gamelist_scan.max_game_id


def _is_writable(path: Path, mount: MountInfo | None) -> bool:
    if mount is not None and mount.read_only:
        return False
    return os.access(path, os.W_OK)


def analyze_card(
    root: Path,
    *,
    mounts: Iterable[MountInfo] | None = None,
) -> CardAnalysis:
    """Analyze a card without writing any files."""
    paths = CardPaths.from_root(root)
    mount_list = read_mounts() if mounts is None else tuple(mounts)
    mount = find_mount_for_path(paths.root, mount_list)

    psx_gamelist = load_gamelist(paths.gamelist)
    gamelist_scan = scan_game_lists(paths.root)
    fileinfo = load_fileinfo(paths.fileinfo)
    usage = shutil.disk_usage(paths.root)

    import_writable = (
        _is_writable(paths.psx_dir, mount)
        and _is_writable(paths.images_dir, mount)
        and _is_writable(paths.gamelist, mount)
        and _is_writable(paths.fileinfo, mount)
    )

    warnings: list[str] = []
    if mount is None:
        warnings.append("Mount information was not found")
    elif mount.read_only:
        warnings.append("Card is mounted read-only")
    if not paths.images_dir.is_dir():
        warnings.append("The PSX images directory is missing")
    if usage.free < LOW_SPACE_THRESHOLD:
        warnings.append("Less than 64 MiB is free on the card")
    if (
        gamelist_scan.max_game_id is not None
        and fileinfo.max_game_id != gamelist_scan.max_game_id
    ):
        warnings.append(
            "Highest game ID differs between gamelists "
            f"({gamelist_scan.max_game_id}) and fileinfo ({fileinfo.max_game_id})"
        )
    if gamelist_scan.duplicate_game_ids:
        duplicate_text = ", ".join(
            str(value) for value in gamelist_scan.duplicate_game_ids
        )
        warnings.append(f"Duplicate game IDs found: {duplicate_text}")
    warnings.extend(psx_gamelist.problems)
    warnings.extend(gamelist_scan.problems)

    return CardAnalysis(
        paths=paths,
        mount=mount,
        total_bytes=usage.total,
        free_bytes=usage.free,
        writable=import_writable,
        psx_games=psx_gamelist.entries,
        gamelist_scan=gamelist_scan,
        fileinfo=fileinfo,
        warnings=tuple(warnings),
    )


def discover_cards(
    *,
    mounts: Iterable[MountInfo] | None = None,
) -> tuple[CardAnalysis, ...]:
    """Discover and analyze mounted CubeGM cards."""
    mount_list = read_mounts() if mounts is None else tuple(mounts)
    analyses: list[CardAnalysis] = []
    for root in discover_card_roots(mount_list):
        analyses.append(analyze_card(root, mounts=mount_list))
    return tuple(analyses)
