from __future__ import annotations

from pathlib import Path

import pytest

from gamestick_manager.core.gameid import GameIdError, propose_next_game_id


def test_proposal_uses_highest_global_id_without_writing(
    card_root: Path,
) -> None:
    fileinfo = card_root / "cubegm" / "fileinfo"
    psx_gamelist = card_root / "roms" / "psx" / "gamelist.xml"
    snes_gamelist = card_root / "roms" / "snes" / "gamelist.xml"
    before = {
        path: path.read_bytes() for path in (fileinfo, psx_gamelist, snes_gamelist)
    }

    proposal = propose_next_game_id(card_root)

    assert proposal.proposed_game_id == 21
    assert proposal.highest_existing_game_id == 20
    assert proposal.fileinfo_game_id == 20
    assert proposal.game_lists_scanned == 2
    assert proposal.active_games == 2
    assert proposal.warnings == ()
    assert {path: path.read_bytes() for path in before} == before


@pytest.mark.parametrize("fileinfo_game_id", [19, 21])
def test_fileinfo_mismatch_blocks_proposal(
    card_root: Path,
    fileinfo_game_id: int,
) -> None:
    (card_root / "cubegm" / "fileinfo").write_text(
        str(fileinfo_game_id),
        encoding="ascii",
    )

    with pytest.raises(GameIdError, match="differs between gamelists"):
        propose_next_game_id(card_root)


def test_duplicate_ids_block_proposal(card_root: Path) -> None:
    duplicate = card_root / "roms" / "gba" / "gamelist.xml"
    duplicate.parent.mkdir()
    duplicate.write_text(
        "<gameList><game><gameid>20</gameid><path>./Other.gba</path></game></gameList>",
        encoding="utf-8",
    )

    with pytest.raises(GameIdError, match=r"Duplicate game IDs.*20"):
        propose_next_game_id(card_root)


def test_failed_gamelist_blocks_proposal(card_root: Path) -> None:
    broken = card_root / "roms" / "gba" / "gamelist.xml"
    broken.parent.mkdir()
    broken.write_text("<gameList><game>", encoding="utf-8")

    with pytest.raises(GameIdError, match="1 file"):
        propose_next_game_id(card_root)


def test_missing_gameid_is_reported_without_blocking(card_root: Path) -> None:
    incomplete = card_root / "roms" / "gba" / "gamelist.xml"
    incomplete.parent.mkdir()
    incomplete.write_text(
        "<gameList><game><path>./Missing.gba</path></game></gameList>",
        encoding="utf-8",
    )

    proposal = propose_next_game_id(card_root)

    assert proposal.proposed_game_id == 21
    assert any("no gameid" in warning for warning in proposal.warnings)


def test_no_valid_ids_blocks_proposal(tmp_path: Path) -> None:
    gamelist = tmp_path / "roms" / "gba" / "gamelist.xml"
    gamelist.parent.mkdir(parents=True)
    gamelist.write_text(
        "<gameList><game><path>./Missing.gba</path></game></gameList>",
        encoding="utf-8",
    )
    (tmp_path / "cubegm").mkdir()
    (tmp_path / "cubegm" / "fileinfo").write_text("20", encoding="ascii")

    with pytest.raises(GameIdError, match="No active game"):
        propose_next_game_id(tmp_path)


def test_missing_gamelists_block_proposal(tmp_path: Path) -> None:
    (tmp_path / "cubegm").mkdir()
    (tmp_path / "cubegm" / "fileinfo").write_text("20", encoding="ascii")

    with pytest.raises(GameIdError, match="No gamelist"):
        propose_next_game_id(tmp_path)


def test_missing_fileinfo_blocks_proposal(tmp_path: Path) -> None:
    gamelist = tmp_path / "roms" / "gba" / "gamelist.xml"
    gamelist.parent.mkdir(parents=True)
    gamelist.write_text(
        "<gameList><game><gameid>20</gameid><path>./Other.gba</path></game></gameList>",
        encoding="utf-8",
    )

    with pytest.raises(GameIdError, match="Could not read CubeGM fileinfo"):
        propose_next_game_id(tmp_path)
