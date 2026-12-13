"""Module entry point for GameStick ROM Manager."""

from __future__ import annotations

from gamestick_manager.cli import main

__all__ = ["main"]


if __name__ == "__main__":
    raise SystemExit(main())
