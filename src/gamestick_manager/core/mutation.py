"""Build complete in-memory gamelist changes for a future game import."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from gamestick_manager.core.gameid import GameIdError, propose_next_game_id
from gamestick_manager.core.gamelist import (
    GameListDocument,
    GameListError,
    GameListTemplateError,
    append_game_from_template,
    find_pbp_game_template,
    load_gamelist_document,
)

IDENTITY_TEMPLATE_FIELDS = frozenset(
    {"image", "zh_CN", "en_US", "zh_TW", "ko_KR", "name"}
)


class GameListMutationError(ValueError):
    """Raised when a complete in-memory gamelist change cannot be planned."""


@dataclass(frozen=True, slots=True)
class FieldChange:
    """One field changed on the copied game element."""

    field: str
    before: str | None
    after: str | None


@dataclass(frozen=True, slots=True)
class GameListMutationPlan:
    """A complete in-memory XML change ready for dry-run presentation."""

    game_id: int
    template_game_id: int
    fileinfo_game_id: int
    serialized_xml: bytes
    changes: tuple[FieldChange, ...]
    warnings: tuple[str, ...]
    document: GameListDocument
    new_game: etree._Element


def _direct_text(element: etree._Element, tag: str) -> str | None:
    for child in element:
        if child.tag == tag:
            if child.text is None:
                return None
            return child.text.strip() or None
    return None


def plan_game_addition(
    root: Path,
    *,
    path: str,
    field_values: Mapping[str, str | None],
) -> GameListMutationPlan:
    """Combine a PBP template, a proposed ID, and explicit metadata in memory."""
    updates = dict(field_values)
    reserved = {"gameid", "path"}.intersection(updates)
    if reserved:
        joined = ", ".join(sorted(reserved))
        raise GameListMutationError(f"Reserved field(s) passed as updates: {joined}")

    try:
        proposal = propose_next_game_id(root)
        document = load_gamelist_document(
            root.resolve() / "roms" / "psx" / "gamelist.xml"
        )
        template = find_pbp_game_template(document)
    except (GameIdError, GameListError) as exc:
        raise GameListMutationError(str(exc)) from exc

    template_game_id_text = _direct_text(template, "gameid")
    if template_game_id_text is None or not template_game_id_text.isdecimal():
        raise GameListMutationError("PBP template has no valid numeric gameid")
    template_game_id = int(template_game_id_text)

    missing_identity_fields = sorted(
        tag
        for tag in IDENTITY_TEMPLATE_FIELDS
        if _direct_text(template, tag) is not None and tag not in updates
    )
    if missing_identity_fields:
        joined = ", ".join(missing_identity_fields)
        raise GameListMutationError(
            "New game must explicitly update or remove template identity fields: "
            f"{joined}"
        )

    try:
        new_game = append_game_from_template(
            document,
            game_id=proposal.proposed_game_id,
            path=path,
            field_values=updates,
        )
    except GameListTemplateError as exc:
        raise GameListMutationError(str(exc)) from exc

    changed_fields = ("gameid", "path", *updates)
    changes = tuple(
        FieldChange(
            field=tag,
            before=_direct_text(template, tag),
            after=_direct_text(new_game, tag),
        )
        for tag in changed_fields
    )
    return GameListMutationPlan(
        game_id=proposal.proposed_game_id,
        template_game_id=template_game_id,
        fileinfo_game_id=proposal.fileinfo_game_id,
        serialized_xml=document.to_bytes(),
        changes=changes,
        warnings=proposal.warnings,
        document=document,
        new_game=new_game,
    )
