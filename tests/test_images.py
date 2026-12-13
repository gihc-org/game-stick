from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage

from gamestick_manager.core.images import ImageValidationError, validate_image


def write_image(path: Path, image_format: str) -> None:
    image = QImage(4, 3, QImage.Format.Format_RGB32)
    image.fill(QColor("steelblue"))
    assert image.save(str(path), image_format)


@pytest.mark.parametrize(
    ("suffix", "image_format"),
    [(".png", "PNG"), (".jpg", "JPEG"), (".JPEG", "JPEG")],
)
def test_png_and_jpeg_artwork_is_validated(
    tmp_path: Path,
    suffix: str,
    image_format: str,
) -> None:
    path = tmp_path / f"logo{suffix}"
    write_image(path, image_format)

    info = validate_image(path)

    assert info.width == 4
    assert info.height == 3
    assert info.file_size == path.stat().st_size
    assert info.image_format in {"png", "jpeg"}


def test_artwork_content_must_match_its_extension(tmp_path: Path) -> None:
    path = tmp_path / "misleading.png"
    write_image(path, "JPEG")

    with pytest.raises(ImageValidationError, match="extension and content"):
        validate_image(path)


@pytest.mark.parametrize(
    ("name", "contents"),
    [("empty.png", b""), ("fake.jpg", b"not an image"), ("logo.gif", b"GIF89a")],
)
def test_invalid_artwork_is_rejected(
    tmp_path: Path,
    name: str,
    contents: bytes,
) -> None:
    path = tmp_path / name
    path.write_bytes(contents)

    with pytest.raises(ImageValidationError):
        validate_image(path)


def test_missing_artwork_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ImageValidationError, match="Could not inspect"):
        validate_image(tmp_path / "missing.png")
