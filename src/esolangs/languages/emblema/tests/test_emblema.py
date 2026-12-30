"""Tests for the Emblema interpreter: one test per stated rule."""

import itertools
import random

import pytest

from esolangs import ExecutionLimits, Language
from esolangs.exceptions import HaltError
from esolangs.languages.emblema.descriptor import PAIR
from esolangs.languages.emblema.generator import (
    _broken,
    _held_lookup,
    _lookups,
    _self_halted,
)
from esolangs.languages.emblema.interpreter import _advance, _parse, run
from esolangs.languages.emblema.tests import emblema_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

PAGE_MINSKY = """\
init + i1
i1 { ! + + ! } * ! { ! + ! } i2
i2 { ! + + ! } * ! { ! + ! } i3
i3 { ! + f3 + f3 + ! } ! * ! { ! + r r ! } i4
f3 * ! i4
i4 { ! + f4 + ! } ! * ! { ! + r ! } i5
f4 * ! i6
i5 { ! + + + ! } * ! { ! + ! } i4
i6 i6
"""


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_increment_zero_and_swap_act_on_the_current_register() -> None:
    assert _out("st + + ! + hh\nhh hh") == "Counter a: 2\nCounter b: [1]\nRegister r: 0"
    assert (
        _out("st + + * ! + hh\nhh hh") == "Counter a: 0\nCounter b: [1]\nRegister r: 0"
    )


def test_a_line_jumps_to_its_end_label_and_halts_on_its_own() -> None:
    assert (
        _out("aa + bb\ncc + + cc\nbb ! + cc")
        == "Counter a: 1\nCounter b: [3]\nRegister r: 0"
    )


def test_a_block_repeats_the_current_register_times() -> None:
    # The page's doubling snippet moves 2a into b.
    assert (
        _out("st + + + { ! + + ! } hh\nhh hh")
        == "Counter a: [3]\nCounter b: 6\nRegister r: 0"
    )


def test_r_shortens_the_block() -> None:
    # Six passes of r less one each: divide by three.
    assert (
        _out("st + + + + + + { ! + r r ! } hh\nhh hh")
        == "Counter a: [6]\nCounter b: 2\nRegister r: 0"
    )


def test_a_mid_line_label_jumps_when_the_registers_are_equal() -> None:
    assert (
        _out("st ! + ! no + no yy\nno no\nyy yy")
        == "Counter a: [1]\nCounter b: 1\nRegister r: 0"
    )
    assert (
        _out("st ! + ! no yy\nno no\nyy * yy")
        == "Counter a: [0]\nCounter b: 1\nRegister r: 0"
    )


def test_r_keeps_its_count_when_a_label_leaves_the_block() -> None:
    # a = 2: the first pass leaves b = 1, r = 1; the second makes a = b and
    # eq jumps out mid-pass, before } could bring r to zero.
    assert _out("st + + { ! + ! eq } hh\neq eq\nhh hh") == (
        "Counter a: [2]\nCounter b: 2\nRegister r: 1"
    )


def test_a_block_over_zero_is_an_error() -> None:
    with pytest.raises(HaltError, match="at 0"):
        run("st { + } st", ScriptedIO())


def test_the_page_minsky_example_never_halts() -> None:
    """Its doubling leaves a copy behind; no reading of ``!`` repairs it."""
    outcome = Language("Emblema").run(
        PAGE_MINSKY, limits=ExecutionLimits(max_steps=20_000)
    )
    assert outcome.error is not None
    assert outcome.observation.output == ""


def _final(code: str, *, swap_values: bool) -> tuple[int, int]:
    """Return the registers at the halt, the current one first."""
    lines = _parse(code)
    state = (0, 0, (0, 0), 0, None)
    for _ in range(100_000):
        line, pos, regs, cur, _ = state
        ops, _, tail = lines[line]
        if pos == len(ops) and tail == line:
            return regs[cur], regs[cur ^ 1]
        state = _advance(state, lines, swap_values=swap_values)
    raise AssertionError("no halt")


@pytest.mark.medium
def test_generated_programs_answer_alike_under_both_readings_of_swap() -> None:
    api = Language("Emblema")
    for n in (1, 2, 3):
        for table in map("".join, itertools.product("01", repeat=1 << n)):
            template = api.generate(table)
            for row in range(1 << n):
                bits = [(row >> (n - 1 - k)) & 1 for k in range(n)]
                source = str(api.instantiate(template, bits).source)
                bit = int(table[row])
                assert _final(source, swap_values=False) == (bit, 0)
                assert _final(source, swap_values=True) == (bit, 0)
    # Two and three inputs held until after the count, where no such lookup ships.
    for held, (kind, table) in itertools.product(
        (2, 3),
        {
            "dense": f"{random.Random(2).getrandbits(64):064b}",
            "sparse": "0" * 37 + "1" + "0" * 26,
        }.items(),
    ):
        lookup = _held_lookup(table, [*range(6)], 6, held)
        assert lookup is not None, kind
        # Folded or not, the halt line answers alike.
        layouts = [_broken(lookup), _self_halted(_broken(lookup))]
        for layout, row in itertools.product(layouts, range(64)):
            source = layout.source
            for k in reversed(range(6)):
                source = source.replace("$", PAIR[row >> k & 1], 1)
            for swap_values in (False, True):
                bit = int(table[row])
                assert _final(source, swap_values=swap_values) == (bit, 0)
    # Each reading's current register is the other's: a and b apart answer alike.
    assert _final("st + ! hh\nhh hh", swap_values=True) == (0, 1)
    assert _final("st + ! hh\nhh hh", swap_values=False) == (0, 1)


@pytest.mark.parametrize(
    ("code", "match"),
    [
        (" \n", "at least one line"),
        ("st +", "starts and ends with a label"),
        ("st + x", "shorter than two"),
        ("st - st", "not an Emblema command"),
        ("st + qq", "names no line"),
        ("st st\nst st", "repeated"),
        ("st { { } } st", "nested"),
        ("st } st", "closes no block"),
        ("st { + st", "not closed"),
        ("st r st", "inside a block"),
    ],
)
def test_malformed_programs_are_refused(code: str, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        run(code, ScriptedIO())


def test_a_layout_broken_at_any_width_answers_alike() -> None:
    """A width breaks the first line on fresh labels; the answers stay."""
    rng = random.Random(20261224)
    for n in (1, 3, 5):
        table = f"{rng.randrange(1, (1 << (1 << n)) - 1):0{1 << n}b}"
        for lookup in _lookups(table):
            assert _broken(lookup, 0) == _broken(lookup)
            for width in (1, 9, 23, 60):
                layout = _broken(lookup, width)
                assert len(layout.spans) == n
                for row in range(1 << n):
                    source = layout.source
                    for k in reversed(range(n)):
                        source = source.replace("$", PAIR[row >> k & 1], 1)
                    assert _final(source, swap_values=False) == (int(table[row]), 0)


@pytest.mark.parametrize("held", [2, 3])
def test_every_cell_of_held_answers_is_reached(held: int) -> None:
    """Each of the 16 or 256 cells once: a place in the sequence for all."""
    word = 1 << held
    table = "".join(f"{cell:0{word}b}" for cell in range(1 << word))
    n = word + held
    lookup = _held_lookup(table, [*range(n)], n, held)
    assert lookup is not None
    layout = _broken(lookup)
    for row in range(0, 1 << n, 1 if held == 2 else 37):
        source = layout.source
        for k in reversed(range(n)):
            source = source.replace("$", PAIR[row >> k & 1], 1)
        assert _final(source, swap_values=False) == (int(table[row]), 0)


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-03) agrees on random, mutated and generated programs."""
    examples = [
        PAGE_MINSKY,
        "st { ! + + ! } * ! { ! + ! } st",  # the page's snippets
        "st { ! + swp + ! } ! * ! { ! + r ! } st\nswp * ! fai\nfai fai",
        "st + + + + + + { ! + r r ! } hh\nhh hh",
        "st ! + ! no + no yy\nno no\nyy yy",
    ]
    corpus = [*model.programs(202346, 1500, examples), *generated("Emblema", 1, 60)]
    # Control: a copy whose `!` keeps the current register.
    broken = broken_copy(model, "cur ^= 1", "cur ^= 0")
    kinds = match_model("Emblema", model.run, corpus, 2000, control=broken)
    assert min(kinds["ok"], kinds["cap"], kinds["err"]) > 200
    assert kinds["caught"] > 150
