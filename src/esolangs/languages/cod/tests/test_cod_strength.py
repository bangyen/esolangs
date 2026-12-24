"""What COD programs can tell: docs/proofs/weaker-classes.md#cod."""

from __future__ import annotations

import random
from itertools import product

import pytest

from esolangs.exceptions import HaltError, InputExhaustedError, ProgramError
from esolangs.languages.cod.interpreter import _Machine, run
from esolangs.languages.cod.tests.cod_circuit import circuit
from esolangs.languages.cod.tests.cod_compiler import (
    Automaton,
    accepts,
    automaton,
    classify,
    compare,
    echo,
    gap,
    parity,
    shed,
    total,
)
from esolangs.runtime.io import ScriptedIO


def _answer(code: str, *numbers: int) -> str:
    io = ScriptedIO("".join(f"{n}\n" for n in numbers))
    run(code, io)
    return io.getvalue()


@pytest.mark.parametrize(
    ("small", "cycle"), [("", "1"), ("01", "110"), ("1101", "01"), ("", "0010")]
)
def test_every_eventually_periodic_set_is_decided(small: str, cycle: str) -> None:
    code = classify(small, cycle)
    expected = small + cycle * 40
    assert "".join(_answer(code, v) for v in range(40)) == expected[:40]


@pytest.mark.parametrize(
    ("one", "other", "more"), [(1, 1, 0), (1, 1, 4), (2, 1, -3), (2, 3, 5), (3, 2, -1)]
)
def test_two_numbers_are_compared(one: int, other: int, more: int) -> None:
    code = compare(one, other, more)
    for x, y in product(range(9), repeat=2):
        less = one * x <= other * y + more
        assert _answer(code, x, y) == ("12" if less else "21"), (x, y)


def test_a_program_with_any_number_of_outputs_shows_all_that_it_reads() -> None:
    """So to tell a relation is to do it with finitely many."""
    code = echo()
    assert _answer(code, 12, 3, 456) == "12-1456-13"
    assert len({_answer(code, *read) for read in product(range(13), repeat=3)}) == 13**3
    # A copy leaves the loop on each way back, and prints or meets the one before.
    counts, loops = shed(again=False), shed(again=True)
    assert _answer(counts, 10) == "10108866442200"
    for v in range(2, 40, 2):
        assert _answer(counts, v) == "".join(f"{n}{n}" for n in range(v, -1, -2))
        with pytest.raises(ProgramError, match="two cods meet"):
            _answer(loops, v)
    assert _answer(loops, 1) == ""


def _wrong_totals(code: str) -> int:
    wrong = 0
    for x, y, z in product(range(2, 23, 4), range(1, 18, 4), range(1, 20, 2)):
        expected = "121" if y + z == x else "211" if y + z < x else "112"
        wrong += _answer(code, x, y, z) != expected
    return wrong


@pytest.mark.medium
def test_a_first_number_is_compared_with_the_sum_of_two_later_ones() -> None:
    assert _wrong_totals(total()) == 0
    # Control: shorter ways out for the two copies of the first number.
    assert _wrong_totals(total(14)) > 10


def _wrong_parities(code: str) -> int:
    wrong = 0
    for x, y, z in product(range(4, 20), range(1, 24, 2), range(1, 16, 2)):
        form = y - x - z if x % 2 == 0 else x - y - z
        if abs(form) > 3:
            continue  # Far from the boundary.
        inside = form >= 0 if x % 2 == 0 else form > 0
        expected = (
            ("43" if inside else "34") if x % 2 == 0 else "21" if inside else "12"
        )
        wrong += _answer(code, x, y, z) != expected
    return wrong


@pytest.mark.medium
def test_the_parity_of_the_first_number_picks_how_the_third_is_read() -> None:
    assert _wrong_parities(parity()) == 0
    # Control: a shorter way for the copy that reads ``y``.
    assert _wrong_parities(parity(12)) > 10


def _wrong_gaps(code: str, *, spare: bool) -> int:
    """Wrong answers to ``z < |x - y|``, or with ``spare`` false ``z < w + |x - y|``."""
    wrong = 0
    for x, y, z in product(range(1, 24, 2), repeat=3):
        # The race for z ignores w; the second prints need an odd one.
        w = (x * y) % 7 if spare else (x * y) % 7 | 1
        if z == w + abs(x - y):
            continue  # On the boundary the two second prints share a tick.
        io = ScriptedIO(f"{x} {y} {z} {w}")
        run(code, io)
        out = io.getvalue()
        first, other = ("1", "3") if out.index("1") < out.index("3") else ("3", "1")
        mine, theirs = ("2", "4") if first == "1" else ("4", "2")
        if spare:
            wrong += (out.index(mine) < out.index(other)) != (z < abs(x - y))
        else:
            told = out.index(mine) < out.index(theirs)
            wrong += told != (z < w + abs(x - y))
    return wrong


@pytest.mark.slow
def test_a_fourth_number_lets_two_cods_race_for_the_third() -> None:
    assert _wrong_gaps(gap(), spare=True) == 0
    # Control: the ways that print 1 and 3 are 26 rows longer.
    assert _wrong_gaps(gap(40), spare=True) > 10
    # Control: with no fourth number the cod that comes second reads past the end.
    with pytest.raises(InputExhaustedError):
        run(gap(), ScriptedIO("3 7 1"))
    # The second prints compare ``z`` with ``w + |x - y|``.
    assert _wrong_gaps(gap(), spare=False) == 0


@pytest.mark.medium
def test_every_finite_automaton_compiles() -> None:
    rng = random.Random(0)
    halted = endless = caught = 0
    for _ in range(12):
        size = rng.randint(1, 4)
        states: Automaton = [
            (rng.randrange(size), rng.randrange(size), rng.random() < 0.5)
            for _ in range(size)
        ]
        # Control: the two bits swapped.
        swapped: Automaton = [(one, zero, last) for zero, one, last in states]
        code = automaton(states)
        width = code.index("\n")
        for length in range(5):
            for bits in product((0, 1), repeat=length):
                io = ScriptedIO("".join(f"{bit}\n" for bit in (*bits, 2)))
                machine = _Machine(code, io)
                for _ in range(6 * width * (length + 2)):
                    if machine.halted:
                        break
                    machine.step()
                assert machine.halted == accepts(states, bits), (states, bits)
                halted += machine.halted
                endless += not machine.halted
                caught += machine.halted != accepts(swapped, bits)
    assert min(halted, endless) > 100
    assert caught > 30


def _wrong_circuits(*, swap: bool) -> int:
    """Count runs whose ending differs from the circuit's value, over all inputs."""
    rng = random.Random(1)
    wrong = 0
    for _ in range(8):
        n, size = rng.randint(2, 3), rng.randint(2, 5)
        gates = [
            (rng.choice(("and", "or")), rng.randrange(n + k), rng.randrange(n + k))
            for k in range(size)
        ]
        for bits in product((0, 1), repeat=n):
            wires = list(bits)
            for kind, x, y in gates:
                wires.append(
                    wires[x] & wires[y] if kind == "and" else wires[x] | wires[y]
                )
            code, text = circuit(list(bits), gates)
            if swap:
                text = text.translate(str.maketrans("13", "31"))
            io = ScriptedIO(text)
            try:
                run(code, io)
                failed = False
            except HaltError:
                failed = True
            wrong += failed != wires[-1] or io.getvalue() != ""
    return wrong


@pytest.mark.medium
def test_halting_evaluates_a_monotone_circuit() -> None:
    assert _wrong_circuits(swap=False) == 0
    # Control: the second reader of each race gets the 3.
    assert _wrong_circuits(swap=True) > 10
