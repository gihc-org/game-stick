from __future__ import annotations

import pytest

from gamestick_manager.core.fat32 import (
    FAT32_MAX_NAME_UTF16_UNITS,
    Fat32NameError,
    fat32_name_key,
    find_fat32_name_collision,
)


def test_case_only_filename_collision_is_detected() -> None:
    assert find_fat32_name_collision("Game.PBP", ["other.pbp", "game.pbp"]) == (
        "game.pbp"
    )


def test_unicode_normalization_and_casefolding_are_applied() -> None:
    assert fat32_name_key("Pokémon.PBP") == fat32_name_key("POKE\u0301MON.pbp")
    fullwidth = "\uff2d\uff59 \uff27\uff41\uff4d\uff45.pbp"
    assert fat32_name_key(fullwidth) == fat32_name_key("my game.PBP")


def test_distinct_names_do_not_collide() -> None:
    assert find_fat32_name_collision("Game 2.pbp", ["Game 1.pbp"]) is None


@pytest.mark.parametrize(
    "name",
    ["", ".", "..", "folder/game.pbp", "folder\\game.pbp", "game.pbp.", "game.pbp "],
)
def test_invalid_fat32_names_are_rejected(name: str) -> None:
    with pytest.raises(Fat32NameError):
        fat32_name_key(name)


def test_fat32_utf16_filename_limit_is_enforced() -> None:
    assert fat32_name_key("a" * FAT32_MAX_NAME_UTF16_UNITS)
    with pytest.raises(Fat32NameError, match="too long"):
        fat32_name_key("a" * (FAT32_MAX_NAME_UTF16_UNITS + 1))
