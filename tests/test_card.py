from __future__ import annotations

from pathlib import Path

import pytest

from gamestick_manager.core.card import (
    CardValidationError,
    analyze_card,
    discover_cards,
)
from gamestick_manager.core.mounts import MountInfo, find_mount_for_path


def test_analyze_card_reports_metadata(card_root: Path) -> None:
    mount = MountInfo(
        mount_point=card_root.resolve(),
        source="/dev/test",
        fs_type="vfat",
        options=frozenset({"rw"}),
    )

    analysis = analyze_card(card_root, mounts=(mount,))

    assert analysis.mount == mount
    assert analysis.read_only is False
    assert analysis.writable is True
    assert len(analysis.psx_games) == 1
    assert analysis.max_game_id == 20
    assert analysis.fileinfo.max_game_id == 20
    assert analysis.warnings == ()


def test_read_only_mount_is_not_writable(card_root: Path) -> None:
    mount = MountInfo(
        mount_point=card_root.resolve(),
        source="/dev/test",
        fs_type="vfat",
        options=frozenset({"ro"}),
    )

    analysis = analyze_card(card_root, mounts=(mount,))

    assert analysis.read_only is True
    assert analysis.writable is False
    assert "Card is mounted read-only" in analysis.warnings


def test_missing_cube_structure_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(CardValidationError, match="Missing required"):
        analyze_card(tmp_path, mounts=())


def test_discover_cards_skips_other_mounts(tmp_path: Path, card_root: Path) -> None:
    mounts = (
        MountInfo(
            mount_point=tmp_path.resolve(),
            source="tmpfs",
            fs_type="tmpfs",
            options=frozenset({"rw"}),
        ),
        MountInfo(
            mount_point=card_root.resolve(),
            source="/dev/test",
            fs_type="vfat",
            options=frozenset({"rw"}),
        ),
    )

    analyses = discover_cards(mounts=mounts)

    assert [analysis.paths.root for analysis in analyses] == [card_root.resolve()]


def test_find_mount_for_path_uses_longest_match(tmp_path: Path) -> None:
    nested = tmp_path / "media" / "card"
    nested.mkdir(parents=True)
    mounts = (
        MountInfo(
            mount_point=tmp_path,
            source="root",
            fs_type="ext4",
            options=frozenset({"rw"}),
        ),
        MountInfo(
            mount_point=nested,
            source="/dev/card",
            fs_type="vfat",
            options=frozenset({"ro"}),
        ),
    )

    assert find_mount_for_path(nested, mounts) == mounts[1]
