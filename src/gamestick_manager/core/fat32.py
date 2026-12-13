"""Filesystem-safe filename comparisons for FAT32 destinations."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable

FAT32_MAX_NAME_UTF16_UNITS = 255


class Fat32NameError(ValueError):
    """Raised when a destination name cannot be represented safely on FAT32."""


def fat32_name_key(name: str) -> str:
    """Return a conservative comparison key for one FAT32 filename."""
    if not name:
        raise Fat32NameError("FAT32 filenames must not be empty")
    if name in {".", ".."}:
        raise Fat32NameError(f"FAT32 filename is reserved: {name!r}")
    if any(character in name for character in ("/", "\\", "\x00")):
        raise Fat32NameError(f"FAT32 filename contains an invalid character: {name!r}")
    if name.endswith((" ", ".")):
        raise Fat32NameError(
            f"FAT32 filenames must not end in a space or dot: {name!r}"
        )
    if len(name.encode("utf-16-le")) // 2 > FAT32_MAX_NAME_UTF16_UNITS:
        raise Fat32NameError(f"FAT32 filename is too long: {name!r}")

    # NFKC is deliberately conservative for compatibility characters. NFC then
    # makes canonically equivalent composed/decomposed names compare equally.
    return unicodedata.normalize(
        "NFC",
        unicodedata.normalize("NFKC", name).casefold(),
    )


def find_fat32_name_collision(
    candidate: str,
    existing_names: Iterable[str],
) -> str | None:
    """Return the first existing name that collides with ``candidate``."""
    candidate_key = fat32_name_key(candidate)
    for existing in existing_names:
        if fat32_name_key(existing) == candidate_key:
            return existing
    return None
