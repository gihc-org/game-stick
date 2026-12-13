"""Validate user-selected PNG and JPEG artwork."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QImageReader

MAX_LOGO_FILE_SIZE = 32 * 1024 * 1024
MAX_LOGO_PIXELS = 50_000_000

_JPEG_SUFFIXES = frozenset({".jpg", ".jpeg"})
_SUPPORTED_SUFFIXES = _JPEG_SUFFIXES | {".png"}
_JPEG_FORMATS = frozenset({"jpeg", "jpg", "jfif"})


class ImageValidationError(ValueError):
    """Raised when selected artwork is not a supported image."""


@dataclass(frozen=True, slots=True)
class ImageInfo:
    """Validated image metadata."""

    path: Path
    image_format: str
    width: int
    height: int
    file_size: int


def validate_image(path: Path) -> ImageInfo:
    """Validate a PNG or JPEG image independently of any SD-card operation."""
    suffix = path.suffix.casefold()
    if suffix not in _SUPPORTED_SUFFIXES:
        raise ImageValidationError(
            f"Artwork must use a .png, .jpg, or .jpeg extension: {path}"
        )

    try:
        file_size = path.stat().st_size
    except OSError as exc:
        raise ImageValidationError(f"Could not inspect artwork {path}: {exc}") from exc
    if file_size == 0:
        raise ImageValidationError(f"Artwork is empty: {path}")
    if file_size > MAX_LOGO_FILE_SIZE:
        raise ImageValidationError(
            f"Artwork is too large: {file_size} bytes (limit {MAX_LOGO_FILE_SIZE})"
        )

    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)
    if not reader.canRead():
        raise ImageValidationError(
            f"Could not read artwork {path}: {reader.errorString()}"
        )

    image_format = bytes(reader.format().data()).decode("ascii", errors="replace")
    image_format = image_format.casefold()
    if image_format != "png" and image_format not in _JPEG_FORMATS:
        raise ImageValidationError(
            f"Unsupported artwork format {image_format!r}; "
            "only PNG and JPEG are allowed"
        )
    if suffix == ".png" and image_format != "png":
        raise ImageValidationError(f"Artwork extension and content disagree: {path}")
    if suffix in _JPEG_SUFFIXES and image_format not in _JPEG_FORMATS:
        raise ImageValidationError(f"Artwork extension and content disagree: {path}")

    size = reader.size()
    if not size.isValid() or size.width() <= 0 or size.height() <= 0:
        raise ImageValidationError(f"Artwork has invalid dimensions: {path}")
    if size.width() * size.height() > MAX_LOGO_PIXELS:
        raise ImageValidationError(
            f"Artwork dimensions are too large: {size.width()}x{size.height()}"
        )

    image = reader.read()
    if image.isNull():
        raise ImageValidationError(
            f"Could not decode artwork {path}: {reader.errorString()}"
        )
    return ImageInfo(
        path=path,
        image_format=image_format,
        width=size.width(),
        height=size.height(),
        file_size=file_size,
    )
