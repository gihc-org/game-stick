"""Read PlayStation PBP metadata with bounded file access."""

from __future__ import annotations

import os
import stat
import struct
from dataclasses import dataclass
from enum import StrEnum
from itertools import pairwise
from pathlib import Path
from typing import BinaryIO, Literal

PBP_MAGIC = b"\x00PBP"
PBP_HEADER_SIZE = 0x28
PBP_HEADER = struct.Struct("<4sI8I")
FAT32_MAX_FILE_SIZE = (1 << 32) - 1

SFO_MAGIC = b"\x00PSF"
SFO_HEADER = struct.Struct("<4s4I")
SFO_ENTRY = struct.Struct("<HHIII")
SFO_UTF8 = 0x0204
MAX_SFO_ENTRIES = 1024
MAX_SFO_SECTION_SIZE = 4 * 1024 * 1024
MAX_ARTWORK_SECTION_SIZE = 16 * 1024 * 1024


class PBPSectionName(StrEnum):
    """Known sections in a PlayStation PBP container."""

    PARAM_SFO = "PARAM.SFO"
    ICON0 = "ICON0.PNG"
    ICON1 = "ICON1.PMF"
    PIC0 = "PIC0.PNG"
    PIC1 = "PIC1.PNG"
    SND0 = "SND0.AT3"
    DATA_PSAR = "DATA.PSAR"


class PBPError(ValueError):
    """Raised when a file is not a safe, supported PBP container."""


class SFOError(PBPError):
    """Raised when a PARAM.SFO section is malformed."""


@dataclass(frozen=True, slots=True)
class PBPSection:
    """One byte range in a PBP file."""

    name: PBPSectionName
    offset: int
    size: int

    @property
    def end(self) -> int:
        """Return the exclusive end offset."""
        return self.offset + self.size


@dataclass(frozen=True, slots=True)
class PBPHeader:
    """Validated PBP header and section ranges."""

    path: Path
    file_size: int
    version: int
    sections: tuple[PBPSection, ...]
    declared_end: int

    def section(self, name: PBPSectionName | str) -> PBPSection:
        """Return a named section."""
        try:
            section_name = PBPSectionName(name)
        except ValueError as exc:
            raise PBPError(f"Unknown PBP section: {name}") from exc
        for section in self.sections:
            if section.name is section_name:
                return section
        raise PBPError(f"PBP section is not mapped: {section_name}")


@dataclass(frozen=True, slots=True)
class PBPInspection:
    """Read-only PBP metadata with a usable title."""

    header: PBPHeader
    title: str
    title_source: Literal["sfo", "filename"]
    warnings: tuple[str, ...]


def _read_exact(stream: BinaryIO, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise PBPError(f"Unexpected end of PBP file while reading {size} bytes")
    return data


def _validate_suffix(path: Path) -> None:
    if path.suffix.casefold() != ".pbp":
        raise PBPError(f"PBP files must use the .pbp extension: {path}")


def read_pbp_header(path: Path) -> PBPHeader:
    """Read and validate only the fixed-size PBP header."""
    _validate_suffix(path)
    try:
        with path.open("rb") as stream:
            file_stat = os.fstat(stream.fileno())
            if not stat.S_ISREG(file_stat.st_mode):
                raise PBPError(f"PBP source is not a regular file: {path}")
            file_size = file_stat.st_size
            if file_size < PBP_HEADER_SIZE:
                raise PBPError(
                    f"PBP file is truncated: {path} has {file_size} bytes, "
                    f"but at least {PBP_HEADER_SIZE} are required"
                )
            if file_size > FAT32_MAX_FILE_SIZE:
                raise PBPError(
                    f"PBP file exceeds the FAT32 file-size limit: {file_size} bytes"
                )
            raw_header = _read_exact(stream, PBP_HEADER_SIZE)
    except PBPError:
        raise
    except OSError as exc:
        raise PBPError(f"Could not read PBP header from {path}: {exc}") from exc

    magic, version, *offset_values = PBP_HEADER.unpack(raw_header)
    if magic != PBP_MAGIC:
        raise PBPError(f"Invalid PBP signature in {path}")

    offsets = tuple(offset_values)
    for name, offset in zip(PBPSectionName, offsets[:-1], strict=True):
        if offset < PBP_HEADER_SIZE or offset > file_size:
            raise PBPError(
                f"PBP section {name} has an invalid offset {offset} "
                f"for a {file_size}-byte file"
            )
    if offsets[-1] < PBP_HEADER_SIZE or offsets[-1] > file_size:
        raise PBPError(
            f"PBP section boundary has an invalid final offset {offsets[-1]} "
            f"for a {file_size}-byte file"
        )
    if any(start > end for start, end in pairwise(offsets)):
        raise PBPError(f"PBP section offsets are not monotonic in {path}")

    sections = tuple(
        PBPSection(name=name, offset=start, size=end - start)
        for name, start, end in zip(
            PBPSectionName,
            offsets[:-1],
            offsets[1:],
            strict=True,
        )
    )
    return PBPHeader(
        path=path,
        file_size=file_size,
        version=version,
        sections=sections,
        declared_end=offsets[-1],
    )


def _read_section_bytes(path: Path, section: PBPSection, limit: int) -> bytes:
    if section.name is PBPSectionName.DATA_PSAR:
        raise PBPError("DATA.PSAR cannot be read by the metadata parser")
    if section.size > limit:
        raise PBPError(
            f"PBP section {section.name} is too large to load: "
            f"{section.size} bytes (limit {limit})"
        )
    if section.size == 0:
        return b""

    try:
        with path.open("rb") as stream:
            current_size = os.fstat(stream.fileno()).st_size
            if section.end > current_size:
                raise PBPError(
                    f"PBP section {section.name} ends outside the current file size"
                )
            stream.seek(section.offset)
            return _read_exact(stream, section.size)
    except PBPError:
        raise
    except OSError as exc:
        raise PBPError(
            f"Could not read PBP section {section.name} from {path}: {exc}"
        ) from exc


def read_pbp_section(
    path: Path,
    name: PBPSectionName | str,
    *,
    max_bytes: int | None = None,
) -> bytes:
    """Read one non-DATA.PSAR section without returning the whole PBP file."""
    header = read_pbp_header(path)
    section = header.section(name)
    if max_bytes is None:
        max_bytes = (
            MAX_SFO_SECTION_SIZE
            if section.name is PBPSectionName.PARAM_SFO
            else MAX_ARTWORK_SECTION_SIZE
        )
    if max_bytes < 0:
        raise ValueError("max_bytes must not be negative")
    return _read_section_bytes(path, section, max_bytes)


def read_pbp_artwork(
    path: Path,
    name: PBPSectionName | str = PBPSectionName.ICON0,
) -> bytes:
    """Read ICON0 or PIC1 as a bounded byte sequence."""
    try:
        section_name = PBPSectionName(name)
    except ValueError as exc:
        raise PBPError(f"Unknown PBP artwork section: {name}") from exc
    if section_name not in (PBPSectionName.ICON0, PBPSectionName.PIC1):
        raise PBPError("Only ICON0.PNG and PIC1.PNG can be read as artwork")
    return read_pbp_section(path, section_name)


def parse_param_sfo_title(data: bytes) -> str:
    """Return the TITLE value from a bounded PARAM.SFO byte sequence."""
    if len(data) > MAX_SFO_SECTION_SIZE:
        raise SFOError("PARAM.SFO exceeds the supported in-memory size")
    if len(data) < SFO_HEADER.size:
        raise SFOError("PARAM.SFO is truncated")

    magic, _version, key_start, data_start, entry_count = SFO_HEADER.unpack_from(data)
    if magic != SFO_MAGIC:
        raise SFOError("Invalid PARAM.SFO signature")
    if entry_count > MAX_SFO_ENTRIES:
        raise SFOError(f"PARAM.SFO has too many entries: {entry_count}")
    if key_start < SFO_HEADER.size or key_start > len(data):
        raise SFOError("PARAM.SFO has an invalid key-table offset")
    if data_start < key_start or data_start > len(data):
        raise SFOError("PARAM.SFO has an invalid data-table offset")

    index_end = SFO_HEADER.size + entry_count * SFO_ENTRY.size
    if index_end > key_start:
        raise SFOError("PARAM.SFO index table overlaps the key table")

    title: str | None = None
    seen_keys: set[str] = set()
    for index in range(entry_count):
        entry_offset = SFO_HEADER.size + index * SFO_ENTRY.size
        key_offset, data_format, data_length, data_max_length, value_offset = (
            SFO_ENTRY.unpack_from(data, entry_offset)
        )

        key_position = key_start + key_offset
        key_end = data.find(b"\x00", key_position, data_start)
        if key_position >= data_start or key_end < 0:
            raise SFOError(f"PARAM.SFO entry {index} has an invalid key offset")
        try:
            key = data[key_position:key_end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SFOError(f"PARAM.SFO entry {index} has an invalid key") from exc
        if not key:
            raise SFOError(f"PARAM.SFO entry {index} has an empty key")
        if key in seen_keys:
            raise SFOError(f"PARAM.SFO contains duplicate key {key!r}")
        seen_keys.add(key)

        if data_length > data_max_length:
            raise SFOError(f"PARAM.SFO entry {key!r} has inconsistent lengths")
        value_start = data_start + value_offset
        value_end = value_start + data_length
        if value_start > len(data) or value_end > len(data):
            raise SFOError(f"PARAM.SFO entry {key!r} points outside the data table")

        if key == "TITLE":
            if data_format != SFO_UTF8:
                raise SFOError("PARAM.SFO TITLE is not UTF-8")
            raw_title = data[value_start:value_end].rstrip(b"\x00")
            try:
                title = raw_title.decode("utf-8").strip()
            except UnicodeDecodeError as exc:
                raise SFOError("PARAM.SFO TITLE is not valid UTF-8") from exc
            if not title:
                raise SFOError("PARAM.SFO TITLE is empty")

    if title is None:
        raise SFOError("PARAM.SFO has no TITLE")
    return title


def inspect_pbp(path: Path) -> PBPInspection:
    """Describe a PBP and extract its title while leaving DATA.PSAR untouched."""
    header = read_pbp_header(path)
    param_section = header.section(PBPSectionName.PARAM_SFO)
    warnings: list[str] = []
    title: str | None = None

    if param_section.size == 0:
        warnings.append("PARAM.SFO is missing; the filename is used as the title")
    else:
        try:
            param_sfo = _read_section_bytes(
                path,
                param_section,
                MAX_SFO_SECTION_SIZE,
            )
            title = parse_param_sfo_title(param_sfo)
        except SFOError as exc:
            warnings.append(f"{exc}; the filename is used as the title")
        except PBPError as exc:
            warnings.append(f"{exc}; the filename is used as the title")

    if title is None:
        fallback = path.stem.strip() or path.name
        return PBPInspection(
            header=header,
            title=fallback,
            title_source="filename",
            warnings=tuple(warnings),
        )
    return PBPInspection(
        header=header,
        title=title,
        title_source="sfo",
        warnings=tuple(warnings),
    )
