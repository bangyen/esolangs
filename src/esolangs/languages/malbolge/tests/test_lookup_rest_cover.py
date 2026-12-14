"""Witness the spill/elimination/domains/geometry/packed deadcode arms.

Every arm below is reachable by real generator behavior but no existing
test exercises it: the halted-machine breaks, the XLAT2 decodes on the
spill/guard paths, the defensive elimination returns, the alphabet and
contact misses in the lookup geometry, and the safe-left fallback in the
coupled encodings. Nothing here is deleted: each arm guards a live path.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping

import pytest

from esolangs.languages.malbolge.generator import lookup_geometry
from esolangs.languages.malbolge.generator.decoder_tail import _Guard, _marker_handoff
from esolangs.languages.malbolge.generator.isa import _ACTIVE, _WORDS, _char_for
from esolangs.languages.malbolge.generator.lookup_diagram import ALL_PHASES, Diagram
from esolangs.languages.malbolge.generator.lookup_domains import (
    _glyph_domains,
    _rejoins,
)
from esolangs.languages.malbolge.generator.lookup_elimination import (
    Factor,
    Witness,
    eliminate,
    take_bucket,
)
from esolangs.languages.malbolge.generator.lookup_geometry import (
    _NAVIGATION,
    _NAVIGATION_WORDS,
    _ORDINARY,
    Alphabet,
    _alphabet,
    _markers,
    _tap,
    geometry,
)
from esolangs.languages.malbolge.generator.packed import (
    _SOURCE_OPS,
    _at,
    _Column,
    _coupled_encodings,
    _Decoder,
    _decoder,
    _Encodings,
    _Operand,
)
from esolangs.languages.malbolge.generator.packed_layout import (
    _LEFT_OPERAND,
    _RIGHT_OPERAND,
    _lookup_glyph,
    _word_column,
)
from esolangs.languages.malbolge.generator.spill import (
    _axis,
    _stage,
    _State,
    _values,
    _walk,
)
from esolangs.languages.malbolge.interpreter import _XLAT2, _Machine
from esolangs.runtime.io import ScriptedIO


def _machine() -> _Machine:
    """A machine whose memory the test may rewrite cell by cell."""
    return _Machine(chr(_char_for("o", 0)), ScriptedIO(""))


def _stamp(machine: _Machine, ops: dict[int, str]) -> None:
    """Install the given instructions at their addresses."""
    for address, op in ops.items():
        machine.memory[address] = _char_for(op, address)


def _halt_source() -> bytearray:
    """A one-cell program that halts on its first step."""
    return bytearray([_char_for("v", 0)])


def test_stage_breaks_when_the_machine_halts_before_the_dispatch() -> None:
    with pytest.raises(AssertionError, match="spill dispatch missed"):
        _stage(_halt_source(), 0)


def test_values_decodes_the_shadow_word_operands() -> None:
    machine = _machine()
    returned = _values(_State(machine, returned=True), {29524: (40, 41)}, 29524)
    assert returned[:2] == tuple(ord(_XLAT2[v - 33]) for v in (40, 41))
    assert len(returned) == 3
    assert _values(_State(machine, returned=False), {29525: (50,)}, 29525)[0] == ord(
        _XLAT2[50 - 33]
    )
    # At 29524 without a return, the prefix encryption does not apply.
    assert _values(_State(machine, returned=False), {29524: (40,)}, 29524)[0] == 40


def test_walk_returns_empty_when_a_state_hits_a_marker() -> None:
    dispatch = _marker_handoff().dispatch
    machine = _machine()
    _stamp(machine, {dispatch[1]: "j"})
    assert _walk(_State(machine, returned=False), {}, {34}, 33) == set()


def test_walk_decodes_a_spill_dispatch_operand() -> None:
    dispatch = _marker_handoff().dispatch
    machine = _machine()
    machine.memory[34] = dispatch.start
    _stamp(machine, {dispatch[1]: "j", dispatch[2]: "j"})
    for pc in dispatch[3:-1]:
        machine.memory[pc] = _char_for("o", pc)
    states = _walk(_State(machine, returned=False), {dispatch[1]: (60,)}, set(), 33)
    decoded = ord(_XLAT2[60 - 33])
    trailing = len(dispatch[3:-1])
    assert (decoded + 1 + trailing) % _WORDS in states


def test_axis_returns_none_when_the_target_is_reserved() -> None:
    dispatch = _marker_handoff().dispatch
    machine = _machine()
    for pc in dispatch[1:-1]:
        machine.memory[pc] = _char_for("o", pc)
    frame = _State(machine, returned=False)
    assert _walk(frame, {}, set(), 33) == {55}
    assert _axis(frame, {55: (40,)}, set(), 33) is None
    assert _axis(frame, {}, {55}, 33) is None


def test_take_bucket_returns_none_without_a_touching_factor() -> None:
    arena = Diagram(2, 100)
    assert take_bucket(arena, [], 0) is None
    root = arena.literal(1, 1)
    pending = [Factor(frozenset({1}), root)]
    assert take_bucket(arena, pending, 0) is None
    assert pending == [Factor(frozenset({1}), root)]


def test_eliminate_skips_a_variable_with_no_bucket() -> None:
    arena = Diagram(1, 100)
    root = arena.literal(0, 1)
    witness = eliminate(arena, [Factor(frozenset({0}), root)], (0, 1))
    assert witness == Witness(ALL_PHASES, [(0, (root,))])


def test_eliminate_reports_contradictory_factors() -> None:
    arena = Diagram(1, 100)
    factors = [
        Factor(frozenset({0}), arena.literal(0, 0)),
        Factor(frozenset({0}), arena.literal(0, 1)),
    ]
    assert eliminate(arena, factors, (0,)) == Witness(0, [])


def test_rejoins_decodes_a_guard_pointer_value() -> None:
    # The raw value decodes to 55, so the guard rejoins at 86 exactly.
    start = 5585
    guard = _Guard(start, 5617, 86)
    raw = 33 + _XLAT2.index(chr(55))
    assert raw != 55  # otherwise True below would not prove the decode fired
    machine = _machine()
    machine.memory[start] = raw
    _stamp(machine, {start + 1: "j"})
    for pc in range(start + 2, guard.stop):
        machine.memory[pc] = _char_for("o", pc)
    assert _rejoins(machine, guard, start - 1, {}, set())


def test_glyph_domains_breaks_when_the_decoder_halts() -> None:
    source = bytearray(_char_for("o", k) for k in range(_WORDS))
    source[0] = _char_for("v", 0)
    decoder = _Decoder(
        bytes(source), (0,) * 128, (), bytes(0), {}, (_Guard(5585, 5617, 86),), range(0)
    )
    with pytest.raises(AssertionError):
        _glyph_domains(decoder, _SOURCE_OPS)


def test_glyph_domains_exhausts_its_walk_without_reaching_a_guard() -> None:
    """The walk can exhaust the certified bound before reaching a guard.

    A `*` writes a large crazy value, a `j` rewinds the data pointer, and
    an `i` timed to that rewind jumps the program counter past both guards
    into a pristine stretch, which it then walks for the remaining steps.
    """
    positions = None
    for star_at in range(1500, 2500):
        if _char_for("*", star_at) % 3 == 0:
            continue
        for rewind_at in range(star_at + 50, star_at + 200):
            jump_at = rewind_at + star_at - _char_for("j", rewind_at)
            if star_at < rewind_at < jump_at < 5500:
                positions = (star_at, rewind_at, jump_at)
                break
        if positions is not None:
            break
    assert positions is not None
    star_at, rewind_at, jump_at = positions
    source = bytearray(_char_for("o", k) for k in range(_WORDS))
    source[star_at] = _char_for("*", star_at)
    source[rewind_at] = _char_for("j", rewind_at)
    source[jump_at] = _char_for("i", jump_at)
    decoder = _Decoder(
        bytes(source), (0,) * 128, (), bytes(0), {}, (_Guard(5585, 5617, 86),), range(0)
    )
    with pytest.raises(AssertionError):
        _glyph_domains(decoder, _SOURCE_OPS)


@pytest.mark.medium
def test_alphabet_returns_none_without_a_legal_glyph() -> None:
    assert _alphabet(0, 33, defaultdict(dict), (0,) * 128) is None


@pytest.mark.medium
def test_geometry_returns_the_nine_role_alphabets() -> None:
    geo = geometry()
    assert len(geo.alphabets) == 9
    assert all(geo.navigation[word] for word in _SOURCE_OPS)


@pytest.mark.medium
def test_geometry_skips_a_marker_whose_alphabet_is_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A None alphabet continues the column scan instead of failing it.

    No live decoder glyph makes _alphabet return None, so the arm is forced
    by answering None once, for a marker whose column has a sibling shape.
    """
    decoder = _decoder()
    glyphs = _glyph_domains(decoder, _SOURCE_OPS)
    selected = {(lane, role) for lane, roles in _ORDINARY.items() for role in roles}
    navigation_columns = {_word_column(word) for word in _NAVIGATION_WORDS}
    real_alphabet = lookup_geometry._alphabet
    target = None
    for column in decoder.columns:
        shapes = [
            (role, marker)
            for role, marker in _markers(column)
            if not (
                role not in selected
                and (role != _NAVIGATION or column not in navigation_columns)
            )
            and real_alphabet(column, marker, glyphs, decoder.hubs) is not None
        ]
        if len(shapes) >= 2:
            target = (column, shapes[0])
            break
    assert target is not None
    column, (role, marker) = target

    def patched(
        call_column: int,
        call_marker: int,
        call_glyphs: Mapping[int, dict[int, int]],
        call_hubs: tuple[int, ...],
    ) -> Alphabet | None:
        if (call_column, call_marker) == (column, marker):
            return None
        return real_alphabet(call_column, call_marker, call_glyphs, call_hubs)

    monkeypatch.setattr(lookup_geometry, "_alphabet", patched)
    geo = geometry()
    assert len(geo.alphabets) == 9
    assert role in geo.alphabets


@pytest.mark.medium
def test_geometry_skips_an_op_whose_tap_has_no_legal_glyph(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An op whose tap address is glyph-less records no contact.

    With the live glyphs every navigation tap is legal, so the miss is
    forced by emptying one tap address that no alphabet read uses.
    """
    decoder = _decoder()
    glyphs = _glyph_domains(decoder, _SOURCE_OPS)
    geo = geometry()
    alphabet_reads = set()
    for column in decoder.columns:
        for _, marker in _markers(column):
            word = column + 1
            for op in _ACTIVE:
                for channel in range(3):
                    alphabet_reads.add(_tap(word, _char_for(op, word), marker, channel))
    doomed = None
    for word, allowed in _SOURCE_OPS.items():
        if len(allowed) < 2:
            continue
        column = _word_column(word)
        slots = tuple(i for i in range(3) if decoder.occupied[word] >> i & 1)
        for role, marker in _markers(column):
            if (
                role not in geo.alphabets
                or _alphabet(column, marker, glyphs, decoder.hubs) is None
            ):
                continue
            for position, op in enumerate(allowed):
                if position == len(allowed) - 1:
                    continue
                raw = _lookup_glyph(word, _char_for(op, word))
                reads = tuple(_tap(word, raw, marker, slot) for slot in slots)
                outside = [a for a in reads if a not in alphabet_reads]
                if outside and glyphs[outside[0]]:
                    doomed = (word, role, op, outside[0])
                    break
            if doomed is not None:
                break
        if doomed is not None:
            break
    assert doomed is not None
    word, role, op, address = doomed
    assert any(c.role == role and c.op == op for c in geo.navigation[word])
    doctored = {a: dict(d) for a, d in glyphs.items()}
    doctored[address] = {}
    monkeypatch.setattr(
        lookup_geometry, "_glyph_domains", lambda _decoder, _ops: doctored
    )
    assert not any(c.role == role and c.op == op for c in geometry().navigation[word])


def test_at_breaks_when_the_machine_halts_before_the_target() -> None:
    machine = _Machine(chr(_char_for("v", 0)), ScriptedIO(""))
    with pytest.raises(AssertionError, match="decoder missed instruction"):
        _at(machine, 12345)


def test_coupled_encodings_falls_back_to_the_safe_left_operand() -> None:
    left = _Encodings(
        by_answer={3: _Operand(_Column(1, {}), "j")},
        safe_with_any_partner={3: _Operand(_Column(2, {}), "<")},
    )
    right = _Encodings(
        by_answer={5: _Operand(_Column(3, {}), "p")},
        safe_with_any_partner={},
    )
    answers = bytearray(_WORDS)
    answers[_LEFT_OPERAND] = 3
    answers[_RIGHT_OPERAND] = 5
    assert _coupled_encodings(
        {_LEFT_OPERAND: left, _RIGHT_OPERAND: right}, answers
    ) == (
        left.safe_with_any_partner[3],
        right.by_answer[5],
    )
