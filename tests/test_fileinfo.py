from __future__ import annotations

from pathlib import Path

import pytest

from gamestick_manager.core.fileinfo import FileInfoError, load_fileinfo


def test_load_fileinfo_preserves_values(tmp_path: Path) -> None:
    path = tmp_path / "fileinfo"
    path.write_text("20457,0,561", encoding="ascii")

    fileinfo = load_fileinfo(path)

    assert fileinfo.values == (20457, 0, 561)
    assert fileinfo.max_game_id == 20457


@pytest.mark.parametrize("contents", ["", "12,,3", "12, invalid", "-1,2"])
def test_invalid_fileinfo_is_rejected(tmp_path: Path, contents: str) -> None:
    path = tmp_path / "fileinfo"
    path.write_text(contents, encoding="ascii")

    with pytest.raises(FileInfoError):
        load_fileinfo(path)
