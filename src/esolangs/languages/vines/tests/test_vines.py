"""Tests for the Vines interpreter: every page example with a stated value."""

from __future__ import annotations

import itertools
import tomllib
from pathlib import Path

import pytest

from esolangs.languages.vines.interpreter import (
    _HEX,
    _advance,
    _entries,
    _Image,
    _Machine,
    run,
)
from esolangs.languages.vines.tests.vines_model import check, gardens
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import after_step, reject_faults

_PAGE = tomllib.loads((Path(__file__).parent / "page_examples.toml").read_text())
NOR, GATES, NOTS = _PAGE["nor"], _PAGE["gates"], _PAGE["nots"]
BRANCH, CREASE, LEAVES, BUDS = (
    _PAGE["branch"],
    _PAGE["crease"],
    _PAGE["leaves"],
    _PAGE["buds"],
)
NUDGE, FLOWERS, GEN1 = _PAGE["nudge"], _PAGE["flowers"], _PAGE["gen1"]
XKCD, XKCD_FUNCTION = _PAGE["xkcd"], _PAGE["xkcd_function"]
BIT_CHECKS, EQUAL, EQUAL_WIDE = _PAGE["bit_checks"], _PAGE["equal"], _PAGE["equal_wide"]
HALF_ADDER = _PAGE["half_adder"]


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def _ends(
    code: str, cells: list[int] | None = None
) -> tuple[dict[int, str], list[int]]:
    """Grow one generation; return each stopped vine's value by its point."""
    image = _Image(code)
    memory = dict(enumerate(cells or []))
    vines = image.seeds
    ends: dict[int, str] = {}
    for row in reversed(image.rows):
        for x, v, _, way in vines:
            if not _entries(row, x, way):
                ends[x] = _HEX[v]
        vines, writes = _advance(vines, row, image.cells, memory)
        memory.update(dict(writes))
    for x, v, _, _ in vines:
        ends[x] = _HEX[v]
    return ends, [memory.get(i, 0) for i in range(image.cells)]


def test_gates_and_merges_give_the_stated_values() -> None:
    assert _ends(NOR)[0] == {8: "A"}
    assert _ends(GATES)[0] == {2: "2", 12: "7", 21: "A", 33: "5"}
    ends = _ends(NOTS)[0]
    assert set(ends.values()) == {"9"}
    # The diagonal NOT reaches the point above its upper /, not the o's column.
    assert max(ends) == 34


def test_a_branch_duplicates_and_a_crease_stops() -> None:
    assert _ends(BRANCH)[0] == {8: "5", 12: "5"}
    # The left vine stops below the crease; the right one reaches the top.
    image = _Image(CREASE)
    vines = image.seeds
    for row in reversed(image.rows):
        vines, _ = _advance(vines, row, 0, {})
    assert [x for x, *_ in vines] == [17]


def test_leaves_shift_and_buds_move_the_pointer() -> None:
    assert _ends(LEAVES)[0] == {1: "4"}
    image = _Image(BUDS)
    vines, pointers = image.seeds, []
    for row in reversed(image.rows):
        vines, _ = _advance(vines, row, image.cells, {})
        pointers += [p for x, _, p, _ in vines if x == 0]
    assert image.cells == 18
    assert pointers == [0, 1, 0, 17, 0, 0]


def test_a_nudge_appends_a_hex_digit_to_the_pointer() -> None:
    image = _Image(NUDGE)
    vines = image.seeds
    for row in reversed(image.rows):
        vines, _ = _advance(vines, row, image.cells, {})
    assert [(x, v, p) for x, v, p, _ in vines] == [(10, 5, 0x60)]


def test_flowers_read_and_write_and_generations_keep_memory() -> None:
    assert _out(FLOWERS) == "Memory: 0 5"
    assert _out(XKCD) == "Memory: 3 4"
    assert _out(XKCD_FUNCTION) == "Memory: 4 0"
    # Generation 1 reads the default 0; the second reads the 8 written above.
    assert _ends(GEN1)[0][4] == "0"
    assert _ends(GEN1, [8, 0])[0][4] == "8"
    assert _out(GEN1) == "Memory: 8 0"


@pytest.mark.parametrize("value", range(16))
def test_the_bit_checks_flag_each_bit(value: int) -> None:
    for bit in range(4):
        cells = [0] * 8
        cells[2 * bit] = value
        flag = _ends(BIT_CHECKS, cells)[1][2 * bit + 1]
        assert flag == (15 if value >> bit & 1 else 0)


@pytest.mark.parametrize("code", [EQUAL, EQUAL_WIDE])
def test_both_equivalence_checks(code: str) -> None:
    for a, b in itertools.product(range(16), repeat=2):
        assert _ends(code, [a, b, 0, 0])[1][2] == (15 if a == b else 0)


def test_the_half_adder_sets_a_carry_of_one() -> None:
    for a, b in itertools.product(range(16), repeat=2):
        assert _ends(HALF_ADDER, [a, b])[1] == [(a + b) >> 4, (a + b) & 15]


def test_a_run_halts_on_an_unchanged_generation() -> None:
    assert _out("|\n@\n|  \\\n|   1\n5") == "Memory:"
    assert _out("@\n|  \\\n5   1") == "Memory: 5 0"
    # Two writes a generation, 7 then 3, end every plane alike.
    assert _out("@\n@>\n|  \\\n7   1") == "Memory: 3 0"


def test_random_gardens_match_the_reference_model() -> None:
    """Seeded: 77 of these 2,000 caught the 2026-12-19 misreadings."""
    examples = [code for code in _PAGE.values() if isinstance(code, str)]
    runs = [check(_Machine, code) for code in gardens(0, 2000, examples)]
    assert any(planes != "syntax" and len(planes) > 2 and out for planes, out in runs)
    assert any(planes != "syntax" and not out and planes[0] for planes, out in runs)

    def spoil(machine: _Machine) -> None:
        machine.cells[0] = 9

    reject_faults(check, _Machine, after_step(_Machine, spoil), FLOWERS)


def test_the_right_vine_wins_a_shared_flower() -> None:
    # F goes straight into the @; 7 slants into it from the right.
    assert _out(" @\n |\\\n | | \\\n F 7  1") == "Memory: 7 0"


def test_a_box_character_off_the_path_is_a_comment() -> None:
    # "any characters that are not on the vine path, even if they are path
    # characters themselves, will be ignored and treated as comments".
    assert _out("         │ c\n @\n |\\\n | | \\\n F 7  1") == "Memory: 7 0"
    with pytest.raises(ValueError, match="box-drawing"):
        _out("@\n│\n5")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("|\n5x", "ground line"),
        ("│\n5", "box-drawing"),
        ("^\n5", "vine on each side"),
        ("/\n5", "pair up"),
        ("<|>\n 5", "both sides"),
    ],
)
def test_malformed_programs_raise(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _out(code)
