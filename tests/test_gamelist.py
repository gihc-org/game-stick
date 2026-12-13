from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from gamestick_manager.core.gamelist import (
    GameListError,
    load_gamelist,
    load_gamelist_document,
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


def test_document_preserves_comments_encoding_and_unknown_fields(
    tmp_path: Path,
) -> None:
    path = tmp_path / "gamelist.xml"
    declaration = b'<?xml version="1.0" encoding="ISO-8859-1"?>'
    path.write_bytes(
        declaration
        + b"""
<!-- top-level comment -->
<gameList>
  <!-- game comment -->
  <game vendor-attribute="keep">
    <gameid>7</gameid>
    <path>Pok\xe9mon.pbp</path>
    <cubeVendorField mode="custom">unknown data</cubeVendorField>
  </game>
</gameList>
"""
    )

    document = load_gamelist_document(path)
    round_trip = document.to_bytes()

    assert document.encoding.upper() == "ISO-8859-1"
    assert round_trip.startswith(declaration)
    assert b"Pok\xe9mon.pbp" in round_trip
    assert b"Pok\xc3\xa9mon.pbp" not in round_trip

    root = etree.fromstring(round_trip)
    game = root.find("game")
    assert game is not None
    assert game.get("vendor-attribute") == "keep"
    unknown = game.find("cubeVendorField")
    assert unknown is not None
    assert unknown.get("mode") == "custom"
    assert unknown.text == "unknown data"
    assert len(root.xpath("//comment()")) == 2


def test_document_preserves_declaration_without_encoding(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    declaration = b"<?xml version='1.0'?>"
    path.write_bytes(declaration + b"<gameList><game /></gameList>")

    round_trip = load_gamelist_document(path).to_bytes()

    assert round_trip.startswith(declaration)
    assert b"encoding=" not in round_trip.split(b"?>", maxsplit=1)[0]


def test_document_does_not_add_missing_declaration(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    path.write_bytes(b"<gameList><game /></gameList>")

    round_trip = load_gamelist_document(path).to_bytes()

    assert not round_trip.startswith(b"<?xml")


def test_document_rejects_unexpected_root(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    path.write_bytes(b"<notGameList />")

    with pytest.raises(GameListError, match="Unexpected root"):
        load_gamelist_document(path)
