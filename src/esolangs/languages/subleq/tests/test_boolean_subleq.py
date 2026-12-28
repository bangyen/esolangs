"""Subleq generator tests."""

import random
from fractions import Fraction

import pytest

from esolangs.generation.bit_lookup import bit_lookup
from esolangs.languages.subleq.generator import (
    _fraction,
    _packed,
    _simplest,
    _simplest_odd,
    subleq,
)
from esolangs.languages.subleq.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from esolangs.runtime.memory import format_integer, parse_int_memory
from scripts import plain_audit
from tests.support.event_io import count_steps


def _execute_count(program: str, text: str) -> tuple[str, int, int]:
    io = ScriptedIO(text + "extra")
    machine = _Machine(program, io)
    steps = count_steps(machine, 1_999_999)
    return io.getvalue(), io.position(), steps


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3])
def test_public_candidate_computes_every_small_table(n) -> None:
    if n == 1:
        _check_io_targets()
    for value in range(1 << (1 << n)):
        table = f"{value:0{1 << n}b}"
        public = subleq(table)
        for row, bit in enumerate(table):
            output, reads, steps = _execute_count(public, f"{row:0{n}b}")
            assert (output, reads) == (bit, n)
            assert steps <= 8 * n + 3


def test_packed_rows_answer() -> None:
    """The row number ends 48 past a power of two, so chunks start 16 rows in."""
    for table in ("0110100110010111" * 4, "1" + "0" * 63, "0" * 63 + "1", "1" * 64):
        program = _packed([32, 16, 8, 4, 2, 1], table)
        for row, bit in enumerate(table):
            assert _execute_count(program, f"{row:06b}")[:2] == (bit, 6)


def test_packed_rows_step_over_ignored_inputs() -> None:
    table = "0110100110010111" * 4
    for weights in ([0, 0, 32, 0, 16, 8, 0, 0, 0, 4, 2, 1, 0], [32, 16, 0, 8, 4, 2, 1]):
        program = _packed(weights, table)
        for row, bit in enumerate(table):
            for filler in "01":
                bits = iter(f"{row:06b}")
                text = "".join(next(bits) if weight else filler for weight in weights)
                assert _execute_count(program, text)[:2] == (bit, len(weights))


def test_fraction_rows_answer() -> None:
    """Row ``r`` is digit ``r + 1`` of p/q, the start remainder folding the rest."""
    tables = ("0110100110010111" * 4, "1" + "0" * 63, "0" * 63 + "1", "01" * 32)
    for table in (*tables, f"{random.Random(1847).getrandbits(128):0128b}"):
        n = len(table).bit_length() - 1
        program = _fraction([1 << i for i in reversed(range(n))], table)
        for row, bit in enumerate(table):
            assert _execute_count(program, f"{row:0{n}b}")[:2] == (bit, n)


def test_fraction_rows_step_over_ignored_inputs() -> None:
    table = "0110100110010111" * 4
    for weights in ([0, 0, 32, 0, 16, 8, 0, 0, 0, 4, 2, 1, 0], [32, 16, 0, 8, 4, 2, 1]):
        program = _fraction(weights, table)
        for row, bit in enumerate(table):
            for filler in "01":
                bits = iter(f"{row:06b}")
                text = "".join(next(bits) if weight else filler for weight in weights)
                assert _execute_count(program, text)[:2] == (bit, len(weights))


@pytest.mark.parametrize("seed", range(40))
def test_the_fraction_is_odd_and_inside_the_table(seed: int) -> None:
    """Even simplest denominators take a mediant; every one lands inside."""
    table = random.Random(seed).getrandbits(64)
    p, q = _simplest_odd(table, 64)
    assert q & 1
    assert Fraction(table, 1 << 64) <= Fraction(p, q) < Fraction(table + 1, 1 << 64)


def _simplest_by_division(an: int, ad: int, bn: int, bd: int) -> tuple[int, int]:
    """One division a term: take the shared whole part off, turn the ends over."""
    h0, h1, k0, k1 = 0, 1, 1, 0
    while True:
        whole = an // ad
        if whole * ad == an or (whole + 1) * bd <= bn:
            top = whole if whole * ad == an else whole + 1
            return top * h1 + h0, top * k1 + k0
        h0, h1 = h1, whole * h1 + h0
        k0, k1 = k1, whole * k1 + k0
        an, ad, bn, bd = bd, bn - whole * bd, ad, an - whole * ad


@pytest.mark.parametrize("bits", [1, 7, 64, 255, 256, 600, 4096])
def test_the_half_gcd_terms_give_the_simplest_fraction(bits: int) -> None:
    """Terms found a half at a time and taken back where they overran."""
    rng = random.Random(bits)
    den = 1 << bits
    for low in (0, den - 1, *(rng.getrandbits(bits) for _ in range(6))):
        p, q, c, d = _simplest(low, den, low + 1, den)
        assert (p, q) == _simplest_by_division(low, den, low + 1, den)
        assert c * q - p * d == 1
        assert 0 < d < q or q == 1


def test_a_fourteen_input_fraction_round_trips_past_the_digit_cap() -> None:
    """``a > b`` on seven bits each: 4,855 digits, past CPython's 4,300 cap."""
    table = plain_audit.benchmark(14)["greater"]
    program = _fraction([1 << i for i in reversed(range(14))], table)
    cells = parse_int_memory(program)
    assert max(len(format_integer(cell)) for cell in cells) > 4300
    assert " ".join(map(format_integer, cells)) == program


def _check_io_targets() -> None:
    for table in ("0110", "00110110", "0110" * 8):
        n = len(table).bit_length() - 1
        weights = [1 << i for i in reversed(range(n))]
        program = bit_lookup(weights, table, direct=True)
        cells = list(map(int, program.split()))
        halt = max(
            i
            for i in range(cells[2], len(cells) - 2, 3)
            if cells[i : i + 3] == [0, 0, -1]
        )
        sites = [i for i in range(cells[2], halt, 3) if -1 in cells[i : i + 2]]
        assert len(sites) == n + 1
        assert all(cells[i + 2] == 0 for i in sites)
        for row in range(1 << n):
            output, consumed, _ = _execute_count(program, f"{row:0{n}b}")
            assert (output, consumed) == (table[row], n)
