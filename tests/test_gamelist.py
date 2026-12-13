from __future__ import annotations

from pathlib import Path

import pytest

from gamestick_manager.core.gamelist import (
    GameListError,
    load_gamelist,
    scan_game_lists,
)


def test_load_gamelist_ignores_comments_and_extracts_title(card_root: Path) -> None:
    gamelist = load_gamelist(card_root / "roms" / "psx" / "gamelist.xml")

    assert len(gamelist.entries) == 1
    assert gamelist.max_game_id == 10
    assert gamelist.entries[0].title == "Example Game"
    assert gamelist.problems == ()


def test_scan_game_lists_finds_highest_global_id(card_root: Path) -> None:
    scan = scan_game_lists(card_root)

    assert scan.files_read == 2
    assert scan.active_games == 2
    assert scan.max_game_id == 20
    assert scan.duplicate_game_ids == ()


def test_malformed_xml_is_rejected(tmp_path: Path) -> None:
    broken = tmp_path / "gamelist.xml"
    broken.write_text("<gameList><game>", encoding="utf-8")

    with pytest.raises(GameListError, match="Could not parse"):
        load_gamelist(broken)
