"""Describe the packed lookup from printer taps and legal decoder glyphs."""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from esolangs.languages.malbolge.generator.isa import _ACTIVE, _char_for
from esolangs.languages.malbolge.generator.lookup_domains import _glyph_domains
from esolangs.languages.malbolge.generator.packed import _SOURCE_OPS, _decoder

from .lookup_layout import (
    _LOOKUP_CENTER_LANE,
    _LOOKUP_STRIDE,
    _LOOKUP_TAP_LANE,
    _lookup_base,
)
from .packed_layout import (
    _HIGH_NAVIGATION_WORDS,
    _SHORT_HUB,
    _lookup_glyph,
    _word_column,
)
from .printers import _MIN_COLUMN_MARKER, _TAPS

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

type Role = tuple[int, str]
type Reads = tuple[int, ...]
type Alphabet = tuple[Reads, ...]
# The two printer alphabets occupy the lanes flanking each restored center.
_LEFT_LANE = (_LOOKUP_CENTER_LANE - 1) % _LOOKUP_STRIDE
_RIGHT_LANE = (_LOOKUP_CENTER_LANE + 1) % _LOOKUP_STRIDE
_ORDINARY = {_LEFT_LANE: "*/ov", _RIGHT_LANE: "/ipv"}
_NAVIGATION = (_LEFT_LANE, "j")
_NAVIGATION_WORDS = _HIGH_NAVIGATION_WORDS


class Contact(NamedTuple):
    """One source instruction's observable lookup addresses."""

    role: Role
    op: str
    reads: tuple[tuple[int, int], ...]


class Geometry(NamedTuple):
    """Address domains, ordinary role taps and navigation contacts."""

    glyphs: dict[int, dict[int, int]]
    alphabets: dict[Role, Alphabet]
    mandatory_ones: dict[Role, set[int]]
    navigation: dict[int, tuple[Contact, ...]]


def _markers(column: int) -> Iterator[tuple[Role, int]]:
    address = _decoder().markers[column]
    for op in _ACTIVE:
        glyph = _char_for(op, address)
        lane = (_LOOKUP_TAP_LANE - glyph) % _LOOKUP_STRIDE
        if glyph >= _MIN_COLUMN_MARKER and lane in _ORDINARY:
            yield (lane, op), glyph


def _tap(word: int, raw: int, marker: int, channel: int) -> int:
    return _lookup_base(word, raw, marker, _decoder().markers) + _TAPS[channel]


def _alphabet(
    column: int,
    marker: int,
    glyphs: Mapping[int, dict[int, int]],
    hubs: tuple[int, ...],
) -> Alphabet | None:
    word = column + 1
    reads = tuple(
        tuple(_tap(word, _char_for(op, word), marker, i) for i in range(len(_TAPS)))
        for op in _ACTIVE
    )
    if not all(
        all(glyphs[a] for a in row)
        and (1 in glyphs[row[0]] or hubs[glyphs[row[0]].get(0, 0)] == _SHORT_HUB)
        for row in reads
    ):
        return None
    return tuple(zip(*reads, strict=True))


def geometry() -> Geometry:
    """Return the exact nine-role geometry used by the selector proof."""
    decoder = _decoder()
    glyphs = _glyph_domains(decoder, _SOURCE_OPS)
    alphabets: dict[Role, Alphabet] = {}
    mandatory: dict[Role, set[int]] = {}
    navigation: dict[int, tuple[Contact, ...]] = {}
    navigation_columns = {_word_column(word) for word in _NAVIGATION_WORDS}
    selected = {(lane, role) for lane, roles in _ORDINARY.items() for role in roles}
    for column in decoder.columns:
        covered = False
        for role, marker in _markers(column):
            if role not in selected and (
                role != _NAVIGATION or column not in navigation_columns
            ):
                continue
            shape = _alphabet(column, marker, glyphs, decoder.hubs)
            if shape is None:
                continue
            covered |= role in selected
            alphabets[role] = shape
            mandatory.setdefault(role, set()).update(
                a for a in shape[0] if decoder.hubs[glyphs[a].get(0, 0)] != _SHORT_HUB
            )
        assert covered
    for word, allowed in _SOURCE_OPS.items():
        column = _word_column(word)
        slots = tuple(i for i in range(len(_TAPS)) if decoder.occupied[word] >> i & 1)
        contacts = []
        for role, marker in _markers(column):
            if (
                role not in alphabets
                or _alphabet(column, marker, glyphs, decoder.hubs) is None
            ):
                continue
            for op in allowed:
                raw = _lookup_glyph(word, _char_for(op, word))
                reads = tuple((slot, _tap(word, raw, marker, slot)) for slot in slots)
                if all(glyphs[address] for _, address in reads):
                    contacts.append(Contact(role, op, reads))
        navigation[word] = tuple(contacts)
    return Geometry(glyphs, alphabets, mandatory, navigation)
