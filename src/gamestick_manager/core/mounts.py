"""Linux mount-table inspection."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

_MOUNTINFO = Path("/proc/self/mountinfo")
_OCTAL_ESCAPE = re.compile(r"\\([0-7]{3})")


class MountTableError(OSError):
    """Raised when Linux mount information cannot be read."""


@dataclass(frozen=True, slots=True)
class MountInfo:
    """Relevant properties of one Linux mount."""

    mount_point: Path
    source: str
    fs_type: str
    options: frozenset[str]

    @property
    def read_only(self) -> bool:
        """Return whether the kernel mounted this filesystem read-only."""
        return "ro" in self.options


def _decode_mount_field(value: str) -> str:
    """Decode the octal escapes used by the Linux mount tables."""
    return _OCTAL_ESCAPE.sub(lambda match: chr(int(match.group(1), 8)), value)


def read_mounts(path: Path = _MOUNTINFO) -> tuple[MountInfo, ...]:
    """Read mount information from Linux's mountinfo file."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise MountTableError(f"Could not read mount information from {path}") from exc

    mounts: list[MountInfo] = []
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue

        try:
            before, after = line.split(" - ", maxsplit=1)
            mount_fields = before.split()
            filesystem_fields = after.split()
            mount_point = Path(_decode_mount_field(mount_fields[4]))
            mount_options = set(mount_fields[5].split(","))
            fs_type = filesystem_fields[0]
            source = _decode_mount_field(filesystem_fields[1])
            super_options = set(filesystem_fields[2].split(","))
        except (IndexError, ValueError) as exc:
            raise MountTableError(
                f"Malformed mount information at {path}:{line_number}"
            ) from exc

        mounts.append(
            MountInfo(
                mount_point=mount_point,
                source=source,
                fs_type=fs_type,
                options=frozenset(mount_options | super_options),
            )
        )

    return tuple(mounts)


def find_mount_for_path(path: Path, mounts: Iterable[MountInfo]) -> MountInfo | None:
    """Return the longest mount point containing ``path``."""
    candidate = path.resolve()
    matching = [
        mount
        for mount in mounts
        if candidate == mount.mount_point.resolve()
        or candidate.is_relative_to(mount.mount_point.resolve())
    ]
    if not matching:
        return None
    return max(matching, key=lambda mount: len(mount.mount_point.parts))


def discover_card_roots(mounts: Iterable[MountInfo]) -> tuple[Path, ...]:
    """Find mounted roots that contain the expected CubeGM structure."""
    roots: set[Path] = set()
    for mount in mounts:
        root = mount.mount_point
        try:
            is_card = (root / "roms" / "psx" / "gamelist.xml").is_file() and (
                root / "cubegm" / "fileinfo"
            ).is_file()
        except OSError:
            continue
        if is_card:
            roots.add(root.resolve())
    return tuple(sorted(roots, key=str))
