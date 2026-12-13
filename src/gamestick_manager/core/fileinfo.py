"""Read the CubeGM fileinfo metadata file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class FileInfoError(ValueError):
    """Raised when CubeGM fileinfo does not match the expected format."""


@dataclass(frozen=True, slots=True)
class FileInfo:
    """The integer values stored in CubeGM's fileinfo file."""

    source: Path
    values: tuple[int, ...]

    @property
    def max_game_id(self) -> int:
        """Return the first value, currently used as the highest game ID."""
        return self.values[0]


def load_fileinfo(path: Path) -> FileInfo:
    """Read and validate CubeGM fileinfo without modifying it."""
    try:
        raw = path.read_text(encoding="ascii")
    except (OSError, UnicodeError) as exc:
        raise FileInfoError(f"Could not read {path}: {exc}") from exc

    stripped = raw.strip()
    if not stripped:
        raise FileInfoError(f"{path} is empty")

    values: list[int] = []
    for position, token in enumerate(stripped.split(","), start=1):
        if not token or not token.isdecimal():
            raise FileInfoError(
                f"{path} has an invalid value at position {position}: {token!r}"
            )
        values.append(int(token))

    return FileInfo(source=path, values=tuple(values))
