from __future__ import annotations

from pathlib import Path

import pytest

from gamestick_manager.core.mounts import (
    MountInfo,
    discover_card_roots,
    read_mounts,
)


def test_read_mounts_decodes_mountpoint_escapes(tmp_path: Path) -> None:
    path = tmp_path / "mountinfo"
    path.write_text(
        (
            "36 25 8:1 / /media/User/My\\040Card rw,nosuid - "
            "vfat /dev/sdb1 rw,uid=1000\n"
        ),
        encoding="utf-8",
    )

    mounts = read_mounts(path)

    assert len(mounts) == 1
    assert mounts[0].mount_point == Path("/media/User/My Card")
    assert mounts[0].fs_type == "vfat"
    assert mounts[0].source == "/dev/sdb1"
    assert mounts[0].read_only is False


def test_discovery_skips_inaccessible_mount(monkeypatch: pytest.MonkeyPatch) -> None:
    mount = MountInfo(
        mount_point=Path("/run/private"),
        source="private",
        fs_type="tmpfs",
        options=frozenset({"ro"}),
    )

    def deny_access(_path: Path) -> bool:
        raise PermissionError("private mount")

    monkeypatch.setattr(Path, "is_file", deny_access)

    assert discover_card_roots((mount,)) == ()
