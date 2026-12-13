"""Read-only GameStick card analysis."""

from gamestick_manager.core.card import (
    CardAnalysis,
    CardPaths,
    CardValidationError,
    analyze_card,
    discover_cards,
)
from gamestick_manager.core.fat32 import (
    Fat32NameError,
    fat32_name_key,
    find_fat32_name_collision,
)
from gamestick_manager.core.fileinfo import FileInfo, FileInfoError, load_fileinfo
from gamestick_manager.core.gamelist import (
    GameEntry,
    GameList,
    GameListDocument,
    GameListError,
    GameListScan,
    load_gamelist,
    load_gamelist_document,
    scan_game_lists,
)
from gamestick_manager.core.images import (
    ImageInfo,
    ImageValidationError,
    validate_image,
)
from gamestick_manager.core.mounts import (
    MountInfo,
    MountTableError,
    discover_card_roots,
    read_mounts,
)
from gamestick_manager.core.pbp import (
    PBPError,
    PBPHeader,
    PBPInspection,
    PBPSection,
    PBPSectionName,
    SFOError,
    inspect_pbp,
    parse_param_sfo_title,
    read_pbp_artwork,
    read_pbp_header,
    read_pbp_section,
)

__all__ = [
    "CardAnalysis",
    "CardPaths",
    "CardValidationError",
    "Fat32NameError",
    "FileInfo",
    "FileInfoError",
    "GameEntry",
    "GameList",
    "GameListDocument",
    "GameListError",
    "GameListScan",
    "ImageInfo",
    "ImageValidationError",
    "MountInfo",
    "MountTableError",
    "PBPError",
    "PBPHeader",
    "PBPInspection",
    "PBPSection",
    "PBPSectionName",
    "SFOError",
    "analyze_card",
    "discover_card_roots",
    "discover_cards",
    "fat32_name_key",
    "find_fat32_name_collision",
    "inspect_pbp",
    "load_fileinfo",
    "load_gamelist",
    "load_gamelist_document",
    "parse_param_sfo_title",
    "read_mounts",
    "read_pbp_artwork",
    "read_pbp_header",
    "read_pbp_section",
    "scan_game_lists",
    "validate_image",
]
