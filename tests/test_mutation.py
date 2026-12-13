from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from gamestick_manager.core.mutation import (
    GameListMutationError,
    plan_game_addition,
)


def make_plan_card(root: Path) -> Path:
    (root / "cubegm").mkdir()
    (root / "cubegm" / "fileinfo").write_text("20", encoding="ascii")
    psx_dir = root / "roms" / "psx"
    psx_dir.mkdir(parents=True)
    (root / "roms" / "snes").mkdir()

    gamelist = psx_dir / "gamelist.xml"
    gamelist.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<gameList>
  <!-- keep this comment -->
  <game vendor-attribute="keep">
    <gameid>10</gameid>
    <path>./Source Game.pbp</path>
    <image>./images/source.png</image>
    <video_id>9</video_id>
    <class_type>9</class_type>
    <game_type>0</game_type>
    <timer>psx</timer>
    <zh_CN>10  源游戏</zh_CN>
    <en_US>10  Source Game</en_US>
    <zh_TW>10  來源遊戲</zh_TW>
    <ko_KR>10  원본 게임</ko_KR>
    <name>SOURCE</name>
    <cubeVendorField mode="custom">unknown data</cubeVendorField>
  </game>
</gameList>
""",
        encoding="utf-8",
    )
    (root / "roms" / "snes" / "gamelist.xml").write_text(
        """<gameList>
  <game><gameid>20</gameid><path>./Other.sfc</path></game>
</gameList>
""",
        encoding="utf-8",
    )
    return gamelist


def new_game_fields() -> dict[str, str | None]:
    return {
        "image": "./images/new-game.png",
        "zh_CN": "21  新游戏",
        "en_US": "21  New Game",
        "zh_TW": "21  新遊戲",
        "ko_KR": "21  새 게임",
        "name": "NEWGAME",
    }


def test_plan_combines_template_id_and_metadata_in_memory(tmp_path: Path) -> None:
    gamelist = make_plan_card(tmp_path)
    before_file = gamelist.read_bytes()

    plan = plan_game_addition(
        tmp_path,
        path="./New Game.pbp",
        field_values=new_game_fields(),
    )

    assert plan.game_id == 21
    assert plan.template_game_id == 10
    assert plan.fileinfo_game_id == 20
    assert plan.warnings == ()
    assert plan.serialized_xml.startswith(b'<?xml version="1.0" encoding="UTF-8"?>')

    changes = {change.field: change for change in plan.changes}
    assert changes["gameid"].before == "10"
    assert changes["gameid"].after == "21"
    assert changes["path"].before == "./Source Game.pbp"
    assert changes["path"].after == "./New Game.pbp"
    assert changes["en_US"].before == "10  Source Game"
    assert changes["en_US"].after == "21  New Game"
    assert changes["image"].after == "./images/new-game.png"

    assert plan.new_game.findtext("gameid") == "21"
    assert plan.new_game.findtext("path") == "./New Game.pbp"
    assert plan.new_game.get("vendor-attribute") == "keep"
    assert plan.new_game.findtext("cubeVendorField") == "unknown data"
    assert plan.new_game.find("cubeVendorField").get("mode") == "custom"  # type: ignore[union-attr]

    root = etree.fromstring(plan.serialized_xml)
    games = root.findall("game")
    assert [game.findtext("gameid") for game in games] == ["10", "21"]
    assert len(root.xpath("//comment()")) == 1

    root_in_memory = plan.document.tree.getroot()
    original = root_in_memory.find("game")
    assert original is not None
    assert original.findtext("gameid") == "10"
    assert original.findtext("name") == "SOURCE"
    assert gamelist.read_bytes() == before_file


def test_plan_can_remove_stale_template_image(tmp_path: Path) -> None:
    make_plan_card(tmp_path)
    fields = new_game_fields()
    fields["image"] = None

    plan = plan_game_addition(
        tmp_path,
        path="./No Image.pbp",
        field_values=fields,
    )

    assert plan.new_game.find("image") is None
    changes = {change.field: change for change in plan.changes}
    assert changes["image"].before == "./images/source.png"
    assert changes["image"].after is None


def test_plan_requires_explicit_identity_field_updates(tmp_path: Path) -> None:
    gamelist = make_plan_card(tmp_path)
    before_file = gamelist.read_bytes()
    fields = new_game_fields()
    del fields["name"]

    with pytest.raises(GameListMutationError, match="identity fields: name"):
        plan_game_addition(
            tmp_path,
            path="./New Game.pbp",
            field_values=fields,
        )

    assert gamelist.read_bytes() == before_file


@pytest.mark.parametrize(
    ("path", "field_values", "message"),
    [
        ("./New Game.bin", new_game_fields(), r"end in \.pbp"),
        (
            "./New Game.pbp",
            {**new_game_fields(), "gameid": "21"},
            "Reserved",
        ),
        (
            "./New Game.pbp",
            {**new_game_fields(), "missingField": "value"},
            "no <missingField>",
        ),
    ],
)
def test_plan_rejects_invalid_changes(
    tmp_path: Path,
    path: str,
    field_values: dict[str, str | None],
    message: str,
) -> None:
    gamelist = make_plan_card(tmp_path)
    before_file = gamelist.read_bytes()

    with pytest.raises(GameListMutationError, match=message):
        plan_game_addition(
            tmp_path,
            path=path,
            field_values=field_values,
        )

    assert gamelist.read_bytes() == before_file
