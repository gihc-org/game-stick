"""Read-only GameStick card analysis."""

from gamestick_manager.core.card import (
    CardAnalysis,
    CardPaths,
    CardValidationError,
    analyze_card,
    discover_cards,
)
from gamestick_manager.core.fileinfo import FileInfo, FileInfoError, load_fileinfo
from gamestick_manager.core.gamelist import (
    GameEntry,
    GameList,
    GameListError,
    GameListScan,
    load_gamelist,
    scan_game_lists,
)
from gamestick_manager.core.mounts import (
    MountInfo,
    MountTableError,
    discover_card_roots,
    read_mounts,
)

__all__ = [
    "CardAnalysis",
    "CardPaths",
    "CardValidationError",
    "FileInfo",
    "FileInfoError",
    "GameEntry",
    "GameList",
    "GameListError",
    "GameListScan",
    "MountInfo",
    "MountTableError",
    "analyze_card",
    "discover_card_roots",
    "discover_cards",
    "load_fileinfo",
    "load_gamelist",
    "read_mounts",
    "scan_game_lists",
]
