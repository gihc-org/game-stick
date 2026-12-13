from __future__ import annotations

import struct
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

import pytest

from gamestick_manager.core.pbp import (
    FAT32_MAX_FILE_SIZE,
    PBP_HEADER,
    PBP_HEADER_SIZE,
    PBP_MAGIC,
    SFO_ENTRY,
    SFO_HEADER,
    SFO_MAGIC,
    SFO_UTF8,
    PBPError,
    PBPSectionName,
    SFOError,
    inspect_pbp,
    parse_param_sfo_title,
    read_pbp_artwork,
    read_pbp_header,
    read_pbp_section,
)


def build_sfo(values: dict[str, bytes]) -> bytes:
    keys = tuple(values)
    keys_blob = b"".join(key.encode("utf-8") + b"\x00" for key in keys)
    key_start = SFO_HEADER.size + len(keys) * SFO_ENTRY.size
    data_start = key_start + len(keys_blob)
    data_start += (-data_start) % 4

    entries = bytearray()
    data_blob = bytearray()
    key_offset = 0
    for key in keys:
        value = values[key]
        value_offset = len(data_blob)
        entries.extend(
            SFO_ENTRY.pack(
                key_offset,
                SFO_UTF8,
                len(value),
                len(value),
                value_offset,
            )
        )
        data_blob.extend(value)
        data_blob.extend(b"\x00" * ((-len(data_blob)) % 4))
        key_offset += len(key.encode("utf-8")) + 1

    header = SFO_HEADER.pack(
        SFO_MAGIC,
        0x00000101,
        key_start,
        data_start,
        len(keys),
    )
    key_padding = b"\x00" * (data_start - key_start - len(keys_blob))
    return header + bytes(entries) + keys_blob + key_padding + bytes(data_blob)


def build_pbp(
    path: Path,
    *,
    param_sfo: bytes,
    icon0: bytes = b"",
    pic1: bytes = b"",
    data_psar: bytes = b"synthetic-data-psar",
) -> tuple[int, ...]:
    section_values = (
        param_sfo,
        icon0,
        b"",
        b"",
        pic1,
        b"",
        data_psar,
    )
    offsets: list[int] = []
    position = PBP_HEADER_SIZE
    for value in section_values:
        offsets.append(position)
        position += len(value)
    offsets.append(position)

    header = PBP_HEADER.pack(PBP_MAGIC, 0x00010000, *offsets)
    path.write_bytes(header + b"".join(section_values))
    return tuple(offsets)


def rewrite_offsets(path: Path, offsets: tuple[int, ...]) -> None:
    header = PBP_HEADER.pack(PBP_MAGIC, 0x00010000, *offsets)
    path.write_bytes(header + path.read_bytes()[PBP_HEADER_SIZE:])


def test_inspect_pbp_reads_bounded_metadata_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "Synthetic Adventure.pbp"
    sfo = build_sfo({"TITLE": b"Synthetic Adventure\x00"})
    icon = b"bounded-icon-bytes"
    build_pbp(path, param_sfo=sfo, icon0=icon, data_psar=b"x" * 1024)

    read_sizes: list[int] = []
    real_path_open = Path.open

    class TrackingStream:
        def __init__(self, stream: BinaryIO) -> None:
            self._stream = stream

        def read(self, size: int = -1) -> bytes:
            if size < 0:
                raise AssertionError("PBP parser attempted an unbounded read")
            read_sizes.append(size)
            return self._stream.read(size)

        def __getattr__(self, name: str) -> object:
            return getattr(self._stream, name)

    @contextmanager
    def tracked_open(
        self: Path,
        *args: object,
        **kwargs: object,
    ) -> object:
        with real_path_open(self, *args, **kwargs) as stream:  # type: ignore[arg-type]
            yield TrackingStream(stream)

    monkeypatch.setattr(Path, "open", tracked_open)

    inspection = inspect_pbp(path)

    assert inspection.title == "Synthetic Adventure"
    assert inspection.title_source == "sfo"
    assert inspection.warnings == ()
    assert read_sizes == [PBP_HEADER_SIZE, len(sfo)]


def test_artwork_is_returned_as_a_bounded_section(tmp_path: Path) -> None:
    path = tmp_path / "game.pbp"
    icon0 = b"\x89PNG\r\n\x1a\nsynthetic-icon"
    pic1 = b"\x89PNG\r\n\x1a\nsynthetic-picture"
    build_pbp(
        path,
        param_sfo=build_sfo({"TITLE": b"Game\x00"}),
        icon0=icon0,
        pic1=pic1,
    )

    assert read_pbp_artwork(path, PBPSectionName.ICON0) == icon0
    assert read_pbp_artwork(path, "PIC1.PNG") == pic1


def test_empty_sections_and_duplicate_offsets_are_supported(tmp_path: Path) -> None:
    path = tmp_path / "empty-art.PBP"
    offsets = build_pbp(path, param_sfo=build_sfo({"TITLE": b"Game\x00"}))

    header = read_pbp_header(path)

    assert offsets[1] == offsets[2]
    assert header.section(PBPSectionName.ICON0).size == 0
    assert read_pbp_artwork(path) == b""


@pytest.mark.parametrize(
    ("param_sfo", "expected_warning"),
    [
        (b"", "PARAM.SFO is missing"),
        (b"broken", "PARAM.SFO is truncated"),
        (build_sfo({"CATEGORY": b"ME\x00"}), "PARAM.SFO has no TITLE"),
    ],
)
def test_invalid_sfo_has_filename_fallback(
    tmp_path: Path,
    param_sfo: bytes,
    expected_warning: str,
) -> None:
    path = tmp_path / "Fallback Title.pbp"
    build_pbp(path, param_sfo=param_sfo)

    inspection = inspect_pbp(path)

    assert inspection.title == "Fallback Title"
    assert inspection.title_source == "filename"
    assert len(inspection.warnings) == 1
    assert expected_warning in inspection.warnings[0]


@pytest.mark.parametrize(
    ("contents", "message"),
    [
        (b"", "truncated"),
        (b"\x00PBP", "truncated"),
        (b"not a PBP" + b"\x00" * 40, "signature"),
    ],
)
def test_invalid_or_truncated_pbp_is_rejected(
    tmp_path: Path,
    contents: bytes,
    message: str,
) -> None:
    path = tmp_path / "broken.pbp"
    path.write_bytes(contents)

    with pytest.raises(PBPError, match=message):
        read_pbp_header(path)


def test_pbp_extension_is_required_case_insensitively(tmp_path: Path) -> None:
    valid_path = tmp_path / "game.PBP"
    build_pbp(valid_path, param_sfo=build_sfo({"TITLE": b"Game\x00"}))
    assert read_pbp_header(valid_path).file_size == valid_path.stat().st_size

    wrong_path = tmp_path / "game.bin"
    wrong_path.write_bytes(valid_path.read_bytes())
    with pytest.raises(PBPError, match=r"\.pbp extension"):
        read_pbp_header(wrong_path)


def test_non_monotonic_or_out_of_bounds_sections_are_rejected(
    tmp_path: Path,
) -> None:
    path = tmp_path / "bad-offsets.pbp"
    offsets = list(build_pbp(path, param_sfo=build_sfo({"TITLE": b"Game\x00"})))
    path_size = path.stat().st_size

    offsets[1] = offsets[2] + 1
    rewrite_offsets(path, tuple(offsets))
    with pytest.raises(PBPError, match="not monotonic"):
        read_pbp_header(path)

    offsets = list(build_pbp(path, param_sfo=build_sfo({"TITLE": b"Game\x00"})))
    offsets[1] = path_size + 1
    rewrite_offsets(path, tuple(offsets))
    with pytest.raises(PBPError, match="invalid offset"):
        read_pbp_header(path)


def test_unreasonably_large_artwork_section_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "large-art.pbp"
    icon_size = 16 * 1024 * 1024 + 1
    icon_end = PBP_HEADER_SIZE + icon_size
    offsets = (
        PBP_HEADER_SIZE,
        PBP_HEADER_SIZE,
        icon_end,
        icon_end,
        icon_end,
        icon_end,
        icon_end,
        icon_end + 1,
    )
    header = PBP_HEADER.pack(PBP_MAGIC, 0x00010000, *offsets)
    path.write_bytes(header)
    with path.open("r+b") as stream:
        stream.seek(icon_end)
        stream.write(b"\x00")

    with pytest.raises(PBPError, match="too large to load"):
        read_pbp_artwork(path)


def test_fat32_file_size_limit_is_checked_before_header_read(tmp_path: Path) -> None:
    path = tmp_path / "too-large.pbp"
    with path.open("wb") as stream:
        stream.seek(FAT32_MAX_FILE_SIZE)
        stream.write(b"\x00")

    with pytest.raises(PBPError, match="FAT32"):
        read_pbp_header(path)


def test_sfo_parser_rejects_invalid_header_and_tables() -> None:
    with pytest.raises(SFOError, match="signature"):
        parse_param_sfo_title(b"X" * SFO_HEADER.size)

    valid = build_sfo({"TITLE": b"Game\x00"})
    damaged = bytearray(valid)
    struct.pack_into("<I", damaged, 8, len(damaged) + 1)
    with pytest.raises(SFOError, match="key-table"):
        parse_param_sfo_title(bytes(damaged))


def test_psar_cannot_be_read_through_metadata_api(tmp_path: Path) -> None:
    path = tmp_path / "game.pbp"
    build_pbp(path, param_sfo=build_sfo({"TITLE": b"Game\x00"}))

    with pytest.raises(PBPError, match=r"DATA\.PSAR"):
        read_pbp_section(path, PBPSectionName.DATA_PSAR)
