"""Read CubeGM-compatible gamelist XML files."""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping
from copy import deepcopy
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from lxml import etree

MAX_GAMELIST_BYTES = 16 * 1024 * 1024
MANUAL_TEST_GAME_IDS = frozenset({19984})
_XML_DECLARATION = re.compile(
    rb"^(?P<declaration><\?xml\s+[^>]*\?>)(?P<separator>[ \t\r\n]*)",
)


class GameListError(ValueError):
    """Raised when a gamelist cannot be read safely."""


class GameListTemplateError(GameListError):
    """Raised when a new game cannot be created from a PBP template."""


@dataclass(slots=True)
class GameListDocument:
    """Editable XML tree with enough source information for a safe round-trip."""

    source: Path
    tree: etree._ElementTree
    encoding: str
    xml_declaration: bytes | None
    declaration_separator: bytes
    bom: bytes

    def to_bytes(self) -> bytes:
        """Serialize in memory using the source declaration and encoding."""
        body = etree.tostring(
            self.tree,
            encoding=self.encoding,
            xml_declaration=False,
        )
        if self.xml_declaration is None:
            return self.bom + body
        return self.bom + self.xml_declaration + self.declaration_separator + body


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
    failed_files: int
    active_games: int
    max_game_id: int | None
    duplicate_game_ids: tuple[int, ...]
    problems: tuple[str, ...]


def _direct_child(element: etree._Element, tag: str) -> etree._Element | None:
    for child in element:
        if child.tag == tag:
            return child
    return None


def _element_text(element: etree._Element, tag: str) -> str | None:
    child = _direct_child(element, tag)
    if child is None or child.text is None:
        return None
    stripped = child.text.strip()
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


def _new_xml_parser() -> etree.XMLParser:
    return etree.XMLParser(
        remove_comments=False,
        remove_blank_text=False,
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
        recover=False,
        strip_cdata=False,
    )


def _source_declaration(raw: bytes) -> tuple[bytes, bytes | None, bytes]:
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    declaration_start = len(bom)
    match = _XML_DECLARATION.match(raw, declaration_start)
    if match is None:
        return bom, None, b""
    return bom, match.group("declaration"), match.group("separator")


def load_gamelist_document(path: Path) -> GameListDocument:
    """Read a gamelist without discarding comments, fields, or source encoding."""
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_GAMELIST_BYTES + 1)
    except OSError as exc:
        raise GameListError(f"Could not read {path}: {exc}") from exc
    if len(raw) > MAX_GAMELIST_BYTES:
        raise GameListError(
            f"Could not parse {path}: file exceeds {MAX_GAMELIST_BYTES} bytes"
        )

    try:
        tree = etree.parse(BytesIO(raw), parser=_new_xml_parser())
    except etree.XMLSyntaxError as exc:
        raise GameListError(f"Could not parse {path}: {exc}") from exc

    root = tree.getroot()
    if root.tag != "gameList":
        raise GameListError(f"Unexpected root element in {path}: {root.tag!r}")

    bom, declaration, separator = _source_declaration(raw)
    return GameListDocument(
        source=path,
        tree=tree,
        encoding=tree.docinfo.encoding or "UTF-8",
        xml_declaration=declaration,
        declaration_separator=separator,
        bom=bom,
    )


def load_gamelist(path: Path) -> GameList:
    """Load one gamelist and return only active game entries."""
    document = load_gamelist_document(path)
    root = document.tree.getroot()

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


def find_pbp_game_template(
    document: GameListDocument,
    *,
    excluded_game_ids: Collection[int] = MANUAL_TEST_GAME_IDS,
) -> etree._Element:
    """Return the first active game entry whose path has a PBP extension."""
    root = document.tree.getroot()
    for game in root.findall("game"):
        raw_game_id = _element_text(game, "gameid")
        try:
            game_id = int(raw_game_id) if raw_game_id is not None else None
        except ValueError:
            game_id = None
        if game_id is None or game_id in excluded_game_ids:
            continue
        path = _element_text(game, "path")
        if path is not None and path.casefold().endswith(".pbp"):
            return game
    raise GameListTemplateError(
        f"No active PBP game is available as a template in {document.source}"
    )


def clone_game_from_template(
    template: etree._Element,
    *,
    game_id: int,
    path: str,
    field_values: Mapping[str, str | None] | None = None,
) -> etree._Element:
    """Deep-copy a game template and replace only explicitly supplied fields."""
    if template.tag != "game":
        raise GameListTemplateError(
            f"Template must be a game element: {template.tag!r}"
        )
    if isinstance(game_id, bool) or game_id < 0:
        raise GameListTemplateError(f"Invalid game ID: {game_id!r}")

    new_path = path.strip()
    if not new_path or not new_path.casefold().endswith(".pbp"):
        raise GameListTemplateError(f"New game path must end in .pbp: {path!r}")
    template_path = _element_text(template, "path")
    if template_path is not None and template_path.casefold() == new_path.casefold():
        raise GameListTemplateError(f"New game path is unchanged: {new_path!r}")

    updates = dict(field_values or {})
    reserved = {"gameid", "path"}.intersection(updates)
    if reserved:
        joined = ", ".join(sorted(reserved))
        raise GameListTemplateError(f"Reserved field(s) passed as updates: {joined}")

    clone = deepcopy(template)
    for tag, value in (("gameid", str(game_id)), ("path", new_path), *updates.items()):
        if value is not None and not isinstance(value, str):
            raise GameListTemplateError(f"Value for <{tag}> must be a string or None")
        element = _direct_child(clone, tag)
        if element is None:
            if value is None:
                continue
            raise GameListTemplateError(f"PBP template has no <{tag}> field")
        if value is None:
            clone.remove(element)
        else:
            element.text = value
    return clone


def append_game_from_template(
    document: GameListDocument,
    *,
    game_id: int,
    path: str,
    field_values: Mapping[str, str | None] | None = None,
    excluded_game_ids: Collection[int] = MANUAL_TEST_GAME_IDS,
) -> etree._Element:
    """Append a new independent PBP game clone to an in-memory gamelist."""
    template = find_pbp_game_template(
        document,
        excluded_game_ids=excluded_game_ids,
    )
    clone = clone_game_from_template(
        template,
        game_id=game_id,
        path=path,
        field_values=field_values,
    )
    document.tree.getroot().append(clone)
    return clone


def scan_game_lists(root: Path) -> GameListScan:
    """Scan all gamelists under ``root`` without retaining their game entries."""
    files_read = 0
    failed_files = 0
    active_games = 0
    max_game_id: int | None = None
    seen_ids: set[int] = set()
    duplicate_ids: set[int] = set()
    problems: list[str] = []

    for path in sorted((root / "roms").glob("*/gamelist.xml")):
        try:
            gamelist = load_gamelist(path)
        except GameListError as exc:
            failed_files += 1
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
        failed_files=failed_files,
        active_games=active_games,
        max_game_id=max_game_id,
        duplicate_game_ids=tuple(sorted(duplicate_ids)),
        problems=tuple(problems),
    )
