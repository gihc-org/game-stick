"""Read CubeGM-compatible gamelist XML files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lxml import etree

_XML_PARSER = etree.XMLParser(
    remove_comments=False,
    resolve_entities=False,
    no_network=True,
    load_dtd=False,
    huge_tree=False,
    recover=False,
)


class GameListError(ValueError):
    """Raised when a gamelist cannot be read safely."""


@dataclass(frozen=True, slots=True)
class GameEntry:
    """One active game element from a gamelist."""

    game_id: int | None
    path: str | None
    image: str | None
    title: str | None


@dataclass(frozen=True, slots=True)
class GameList:
    """Parsed active entries and non-fatal validation problems."""

    source: Path
    entries: tuple[GameEntry, ...]
    problems: tuple[str, ...]

    @property
    def max_game_id(self) -> int | None:
        """Return the highest valid game ID in this list."""
        ids = [entry.game_id for entry in self.entries if entry.game_id is not None]
        return max(ids, default=None)


@dataclass(frozen=True, slots=True)
class GameListScan:
    """Summary of all gamelists below one card root."""

    files_read: int
    active_games: int
    max_game_id: int | None
    duplicate_game_ids: tuple[int, ...]
    problems: tuple[str, ...]


def _element_text(element: etree._Element, tag: str) -> str | None:
    value = element.findtext(tag)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _display_title(
    game_id: int | None,
    english_title: str | None,
    name: str | None,
    path: str | None,
) -> str | None:
    title = english_title or name
    if title is None and path is not None:
        title = Path(path).stem
    if title is None:
        return None
    if game_id is not None:
        prefix = f"{game_id} "
        if title.startswith(prefix):
            title = title[len(prefix) :]
    return title.strip() or None


def load_gamelist(path: Path) -> GameList:
    """Load one gamelist and return only active game entries."""
    try:
        document = etree.parse(str(path), parser=_XML_PARSER)
    except (OSError, etree.XMLSyntaxError) as exc:
        raise GameListError(f"Could not parse {path}: {exc}") from exc

    root = document.getroot()
    if root.tag != "gameList":
        raise GameListError(f"Unexpected root element in {path}: {root.tag!r}")

    entries: list[GameEntry] = []
    problems: list[str] = []
    for index, element in enumerate(root.findall("game"), start=1):
        raw_game_id = _element_text(element, "gameid")
        game_id: int | None = None
        if raw_game_id is None:
            problems.append(f"Game {index} has no gameid")
        else:
            try:
                game_id = int(raw_game_id)
            except ValueError:
                problems.append(f"Game {index} has invalid gameid {raw_game_id!r}")

        game_path = _element_text(element, "path")
        if game_path is None:
            problems.append(f"Game {index} has no path")

        entries.append(
            GameEntry(
                game_id=game_id,
                path=game_path,
                image=_element_text(element, "image"),
                title=_display_title(
                    game_id,
                    _element_text(element, "en_US"),
                    _element_text(element, "name"),
                    game_path,
                ),
            )
        )

    return GameList(source=path, entries=tuple(entries), problems=tuple(problems))


def scan_game_lists(root: Path) -> GameListScan:
    """Scan all gamelists under ``root`` without retaining their game entries."""
    files_read = 0
    active_games = 0
    max_game_id: int | None = None
    seen_ids: set[int] = set()
    duplicate_ids: set[int] = set()
    problems: list[str] = []

    for path in sorted((root / "roms").glob("*/gamelist.xml")):
        try:
            gamelist = load_gamelist(path)
        except GameListError as exc:
            problems.append(str(exc))
            continue

        files_read += 1
        active_games += len(gamelist.entries)
        problems.extend(f"{path}: {problem}" for problem in gamelist.problems)
        for entry in gamelist.entries:
            if entry.game_id is None:
                continue
            if entry.game_id in seen_ids:
                duplicate_ids.add(entry.game_id)
            seen_ids.add(entry.game_id)
            if max_game_id is None or entry.game_id > max_game_id:
                max_game_id = entry.game_id

    return GameListScan(
        files_read=files_read,
        active_games=active_games,
        max_game_id=max_game_id,
        duplicate_game_ids=tuple(sorted(duplicate_ids)),
        problems=tuple(problems),
    )
