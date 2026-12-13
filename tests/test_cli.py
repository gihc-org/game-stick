from __future__ import annotations

from pathlib import Path

from gamestick_manager.cli import main


def test_scan_card_path(
    card_root: Path,
    capsys: object,
) -> None:
    assert main(["scan", str(card_root)]) == 0

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert f"Card: {card_root.resolve()}" in captured.out
    assert "PSX games: 1" in captured.out
    assert "Highest game ID: 20" in captured.out
    assert "Example Game" in captured.out


def test_scan_unknown_path_fails(tmp_path: Path, capsys: object) -> None:
    assert main(["scan", str(tmp_path)]) == 2

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "error: Missing required CubeGM file" in captured.err
