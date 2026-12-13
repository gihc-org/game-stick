from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from gamestick_manager.core.gamelist import (
    MANUAL_TEST_GAME_IDS,
    GameListError,
    GameListTemplateError,
    append_game_from_template,
    find_pbp_game_template,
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


def test_append_game_from_template_deep_copies_active_pbp(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    path.write_bytes(
        b'<?xml version="1.0" encoding="ISO-8859-1"?>\n'
        b"<gameList>\n"
        b"  <!-- commented template: <path>./Disabled.pbp</path> -->\n"
        b"  <game><gameid>3</gameid><path>./Other.sfc</path></game>\n"
        b'  <game vendor-attribute="keep">\n'
        b"    <!-- cloned comment -->\n"
        b"    <gameid>7</gameid>\n"
        b"    <path>./Source.PBP</path>\n"
        b"    <image>./images/source.png</image>\n"
        b"    <en_US>7 Source Game</en_US>\n"
        b"    <name>7 Source Game</name>\n"
        b'    <cubeVendorField mode="custom">unknown data</cubeVendorField>\n'
        b"  </game>\n"
        b"</gameList>\n"
    )
    document = load_gamelist_document(path)
    before_file = path.read_bytes()
    template = find_pbp_game_template(document)
    before_template = etree.tostring(template)

    new_game = append_game_from_template(
        document,
        game_id=99,
        path="./New Game.pbp",
        field_values={
            "en_US": "99 New Game",
            "name": "99 New Game",
            "image": "./images/new-game.png",
        },
    )

    assert new_game is not template
    assert new_game.get("vendor-attribute") == "keep"
    assert new_game.findtext("gameid") == "99"
    assert new_game.findtext("path") == "./New Game.pbp"
    assert new_game.findtext("en_US") == "99 New Game"
    assert new_game.findtext("cubeVendorField") == "unknown data"
    assert new_game.find("cubeVendorField") is not None
    assert new_game.find("cubeVendorField").get("mode") == "custom"  # type: ignore[union-attr]
    assert len(new_game.xpath(".//comment()")) == 1

    assert etree.tostring(template) == before_template
    assert path.read_bytes() == before_file

    root = etree.fromstring(document.to_bytes())
    assert len(root.findall("game")) == 3
    assert len(root.xpath("//comment()")) == 3


@pytest.mark.parametrize(
    ("game_id", "path", "field_values", "message"),
    [
        (100, "./Source.PBP", None, "unchanged"),
        (100, "./New Game.bin", None, r"end in \.pbp"),
        (100, "./New Game.pbp", {"missingField": "value"}, "no <missingField>"),
        (100, "./New Game.pbp", {"gameid": "100"}, "Reserved"),
        (-1, "./New Game.pbp", None, "Invalid game ID"),
    ],
)
def test_template_clone_rejects_unsafe_updates(
    tmp_path: Path,
    game_id: int,
    path: str,
    field_values: dict[str, str] | None,
    message: str,
) -> None:
    source = tmp_path / "gamelist.xml"
    source.write_bytes(
        b"<gameList><game><gameid>7</gameid><path>./Source.pbp</path></game></gameList>"
    )
    document = load_gamelist_document(source)
    before = etree.tostring(document.tree)

    with pytest.raises(GameListTemplateError, match=message):
        append_game_from_template(
            document,
            game_id=game_id,
            path=path,
            field_values=field_values,
        )

    assert etree.tostring(document.tree) == before


def test_missing_pbp_template_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    path.write_bytes(
        b"<gameList><game><gameid>1</gameid><path>./Other.sfc</path></game></gameList>"
    )

    with pytest.raises(GameListTemplateError, match="No active PBP"):
        find_pbp_game_template(load_gamelist_document(path))


def test_manual_test_game_block_is_not_used_as_template(tmp_path: Path) -> None:
    path = tmp_path / "gamelist.xml"
    path.write_bytes(
        b"<gameList>\n"
        b"  <game>\n"
        b"    <gameid>19984</gameid>\n"
        b"    <path>./resident/resident.pbp</path>\n"
        b"    <image>./images/resident.jpeg</image>\n"
        b"    <name>84efa24e-9387-4092-9876-bfde8339b2f8</name>\n"
        b"  </game>\n"
        b"  <game>\n"
        b"    <gameid>19969</gameid>\n"
        b"    <path>./Tomb Raider.pbp</path>\n"
        b"    <image>./images/Tomb Raider.png</image>\n"
        b"    <name>GMLYgmly</name>\n"
        b"  </game>\n"
        b"</gameList>\n"
    )

    template = find_pbp_game_template(load_gamelist_document(path))

    assert 19984 in MANUAL_TEST_GAME_IDS
    assert template.findtext("gameid") == "19969"
    assert template.findtext("path") == "./Tomb Raider.pbp"
