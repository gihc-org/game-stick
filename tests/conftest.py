from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def card_root(tmp_path: Path) -> Path:
    (tmp_path / "cubegm").mkdir()
    (tmp_path / "roms" / "psx" / "images").mkdir(parents=True)

    (tmp_path / "cubegm" / "fileinfo").write_text("20,1", encoding="ascii")
    (tmp_path / "roms" / "psx" / "gamelist.xml").write_text(
        """<?xml version="1.0"?>
<gameList>
  <!-- <game><gameid>999</gameid><path>./disabled.pbp</path></game> -->
  <game>
    <gameid>10</gameid>
    <path>./Example.pbp</path>
    <image>./images/Example.png</image>
    <en_US>10  Example Game</en_US>
    <name>ignored-name</name>
  </game>
</gameList>
""",
        encoding="utf-8",
    )
    (tmp_path / "roms" / "snes").mkdir()
    (tmp_path / "roms" / "snes" / "gamelist.xml").write_text(
        """<?xml version="1.0"?>
<gameList>
  <game><gameid>20</gameid><path>./Other.sfc</path></game>
</gameList>
""",
        encoding="utf-8",
    )
    return tmp_path
