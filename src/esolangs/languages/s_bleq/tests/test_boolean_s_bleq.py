"""S*bleq generator tests."""

import random

import pytest

import esolangs
from esolangs.languages.s_bleq import generator as boolean
from esolangs.runtime.memory import format_integer, parse_int_memory
from tests.generators.boolean_runners import _runner
from tests.proofs._packed_subtract import numbered_table

run_sbleq = _runner("s_bleq")


def test_numbered_blocks_answer() -> None:
    table = numbered_table(16)
    program = boolean.s_bleq(table)
    for row in (0, 16):
        assert run_sbleq(program, list(f"{row:016b}")) == table[row]


def test_packed_rows_answer() -> None:
    """The row number ends 48 past a power of two, so chunks start 16 rows in."""
    for table in ("0110100110010111" * 4, "1" + "0" * 63, "0" * 63 + "1", "1" * 64):
        program = boolean._packed([32, 16, 8, 4, 2, 1], table)
        for row in range(64):
            assert run_sbleq(program, list(f"{row:06b}")) == table[row]


def test_packed_rows_step_over_ignored_inputs() -> None:
    table = "0110100110010111" * 4
    for weights in ([0, 0, 32, 0, 16, 8, 0, 0, 0, 4, 2, 1, 0], [32, 16, 0, 8, 4, 2, 1]):
        program = boolean._packed(weights, table)
        for row in range(64):
            for filler in "01":
                bits = iter(f"{row:06b}")
                text = [next(bits) if weight else filler for weight in weights]
                assert run_sbleq(program, text) == table[row]


def test_fraction_answers_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every row, whole interval or parts, an input ignored between and around."""
    rows = random.Random(28)
    for weights in ([16, 8, 4, 2, 1], [0, 16, 8, 0, 4, 2, 1, 0], [16, 8, 4, 2, 1, 0]):
        table = "".join(rows.choice("01") for _ in range(32))
        for splits in ((1,), (1, 2, 4)):
            monkeypatch.setattr(boolean, "_SPLITS", splits)
            program = boolean._fraction(weights, table)
            assert program is not None
            for row in range(32):
                bits = iter(f"{row:05b}")
                text = [next(bits) if weight else "1" for weight in weights]
                assert run_sbleq(program, text) == table[row]


def test_simplest_fraction_is_the_simplest_in_its_interval() -> None:
    for a, b, c, d in ((0, 1, 1, 3), (1, 3, 1, 2), (5, 16, 6, 16), (7, 8, 1, 1)):
        p, q = boolean._simplest(a, b, c, d)
        assert a * q < p * b
        assert p * d < c * q
        assert not any(
            a * small < top * b and top * d < c * small
            for small in range(1, q)
            for top in range(small + 1)
        )


def _one_term_at_a_time(a: int, b: int, c: int, d: int) -> tuple[int, int]:
    """The simplest fraction in ``(a/b, c/d)``, a division a term."""
    m00, m01, m10, m11 = 1, 0, 0, 1
    while True:
        whole = a // b
        if (whole + 1) * d < c:
            top, bottom = whole + 1, 1
            break
        if a == whole * b:
            k = d // (c - whole * d) + 1
            top, bottom = whole * k + 1, k
            break
        m00, m01 = m00 * whole + m01, m00
        m10, m11 = m10 * whole + m11, m10
        a, b, c, d = d, c - whole * d, b, a - whole * b
    return m00 * top + m01 * bottom, m10 * top + m11 * bottom


def test_terms_from_leading_bits_match_one_division_a_term() -> None:
    """The terms found from the top halves are every term, on long intervals."""
    draw = random.Random(7)
    for size in (129, 300, 1000, 2048):
        for _ in range(20):
            low = draw.getrandbits(size)
            for parts in (1, 2, 4):
                for part in range(parts):
                    end, den = low * parts + part, parts << size
                    assert boolean._simplest(
                        end, den, end + 1, den
                    ) == _one_term_at_a_time(end, den, end + 1, den)


def test_fraction_literals_round_trip_at_n14() -> None:
    """Literals of thousands of digits print and parse back whole."""
    draw = random.Random(14)
    table = "".join(draw.choice("01") for _ in range(1 << 14))
    program = boolean._fraction([1 << 13 - i for i in range(14)], table)
    assert program is not None
    cells = parse_int_memory(program)
    assert " ".join(map(format_integer, cells)) == program
    assert max(map(len, program.split())) > 2000
    assert run_sbleq(program, list(f"{12345:014b}")) == table[12345]


def test_halves_and_quarters_shorten_product_bit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The whole interval's simplest ``q`` is even; a part's is odd."""
    table = "".join(str((row >> 3) * (row & 7) >> 2 & 1) for row in range(64))
    assert len(boolean.s_bleq(table)) == 174
    monkeypatch.setattr(boolean, "_SPLITS", (1,))
    assert len(boolean.s_bleq(table)) == 239


def test_balanced_programs_keep_their_literals_short() -> None:
    """Balanced, the race without a fraction is squarer than one long literal."""
    draw = random.Random(10)
    table = "".join(draw.choice("01") for _ in range(1 << 10))
    assert len(boolean.s_bleq(table)) < len(boolean.s_bleq(table, fraction=False))
    program = str(esolangs.generate("S*bleq", table, balance=True).source)
    assert max(map(len, program.split())) < 20
    for row in (0, 513, 1023):
        assert run_sbleq(program, list(f"{row:010b}")) == table[row]
