from __future__ import annotations

import pytest

from gamestick_manager import __version__
from gamestick_manager.__main__ import main


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    assert "usage: gamestick-manager" in capsys.readouterr().out


def test_version_output(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"gamestick-manager {__version__}"


def test_runtime_dependencies_are_available() -> None:
    from lxml import etree
    from PySide6 import __version__ as pyside_version

    assert etree.LXML_VERSION
    assert pyside_version
