"""Covers :mod:`esolangs.languages.slow_acv_mammalian.generator`."""

import random
import re
from itertools import product

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import balance_score
from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian._sums import Sum
from esolangs.languages.slow_acv_mammalian.dialect import (
    DEFAULT_MODULI,
    MammalianModuli,
)
from esolangs.languages.slow_acv_mammalian.interpreter import _Machine, run
from esolangs.languages.slow_acv_mammalian.wrapping import (
    _balance_mammalian,
    _mammalian,
)
from esolangs.runtime.io import ScriptedIO
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import measure_run
from tests.support.witness_tables import parity, row_bits

DIALECTS = [
    MammalianModuli(*dialect)
    for dialect in product((255, 256), (255, 256), ("at", "after"))
]


def _settings(moduli: MammalianModuli) -> dict[str, object]:
    return {
        "cell_modulus": moduli.cell_modulus,
        "io_modulus": moduli.io_modulus,
        "leapfrog_resume": moduli.leapfrog_resume,
    }


def _check(source: str, table: str, rows, moduli=DEFAULT_MODULI) -> None:
    n = len(table).bit_length() - 1
    for row in rows:
        io = ScriptedIO(f"{row:0{n}b}")
        run(source, io, **_settings(moduli))
        assert io.getvalue() == table[row], row
        assert io.reads == n


def _on(used: list[int], n: int, answers: str) -> str:
    """Return the ``n``-input table of ``answers`` read at the inputs ``used``."""
    return "".join(
        answers[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
        for row in range(1 << n)
    )


def _dense(n: int, seed: int = 1847) -> str:
    return f"{random.Random(seed).getrandbits(1 << n):0{1 << n}b}"


@pytest.mark.parametrize("moduli", DIALECTS, ids=str)
def test_every_dialect_answers_every_small_table(moduli) -> None:
    """The doubled sum alone, whichever program ships."""
    for table in ("01", "10", "0010", "0110", "00101101", _dense(5)):
        lookup = input_weights(table, len(table).bit_length() - 1)
        for source in (
            boolean._doubled(lookup, moduli),
            boolean.slow_acv_mammalian(table, **_settings(moduli)),
        ):
            _check(source, table, range(len(table)), moduli)


@pytest.mark.medium
@pytest.mark.parametrize("moduli", DIALECTS, ids=str)
def test_inputs_past_eight_add_whole_moduli(moduli) -> None:
    """The last row's low half fills the modulus: at a sum of 2 it wrapped."""
    for n in (9, 10):
        table = _dense(n)
        source = boolean._doubled(input_weights(table, n), moduli)
        rows = [0, 255, 256, 511, (1 << n) - 1, 1 << n - 1, (1 << n - 1) - 1]
        _check(source, table, rows, moduli)


@pytest.mark.parametrize(("n", "io"), [(14, 255), (15, 256)])
def test_no_input_pops_more_cells_than_the_zeros_before_it(n: int, io: int) -> None:
    """The least arities where the pops ran past the zeros into the sum."""
    moduli = MammalianModuli(256, io)
    table = _dense(n)
    source = boolean._doubled(input_weights(table, n), moduli)
    rows = random.Random(n).sample(range(1 << n - 1, 1 << n), 8)
    _check(source, table, [0, *rows], moduli)


@pytest.mark.medium
def test_a_high_input_leaves_one_sum_length_and_place() -> None:
    """Only the sum tells a 1 from a 0 once an input past eight is added."""
    for cell, io_modulus in product((255, 256), (255, 256)):
        ends = []
        for bits in ("00", "01", "10", "11"):
            st = Sum(MammalianModuli(cell, io_modulus))
            boolean._open_high(st)
            boolean._add_high(st, 4 * io_modulus)
            boolean._add_high(st, 2 * io_modulus)
            machine = _Machine(
                " ".join(st.out),
                ScriptedIO(bits),
                cell_modulus=cell,
                io_modulus=io_modulus,
            )
            while not machine.halted:
                machine.step()
            first = machine.lst[0]
            assert (machine.ptr, machine.acc, len(first)) == (0, 0, st.size)
            assert first[0] == st.head(0)
            ends.append(sum(first[1:]) - st.rest)
        assert ends == [io_modulus * times for times in (0, 2, 4, 6)]


def test_a_discard_pops_every_byte_it_read() -> None:
    """Array 0 keeps its cells and gains zeros; the accumulator ends clear."""
    for size, reads in product((1, 2, 5, 6), (1, 2, 3)):
        st = Sum(DEFAULT_MODULI)
        st.out += ["EXCRETE"] * (size - 1)
        st.size = size
        st.discard(reads)
        assert st.size == 2 * size
        for bits in range(1 << reads):
            machine = _Machine(" ".join(st.out), ScriptedIO(f"{bits:0{reads}b}"))
            while not machine.halted:
                machine.step()
            assert machine.lst[0] == (1, *[0] * (2 * size - 1)), (size, reads)
            assert (machine.acc, machine.ptr) == (0, 0), (size, reads)


@pytest.mark.medium
def test_ignored_inputs_leave_the_sum_alone() -> None:
    """Leading, inner and trailing ones, among the high inputs and the low."""
    rng = random.Random(1847)
    for used in (
        [0, 1, 2],
        [3, 4, 5],
        [1, 3, 4],
        [2, 4, 7],
        [0, 1, 2, 3, 5, 7, 9, 10],
        [0, 2, 3, 4, 5, 6, 7, 8, 10],
    ):
        n = used[-1] + 1 + used[0] % 2
        table = _on(used, n, _dense(len(used)))
        rows = [0, len(table) - 1, *(rng.randrange(1 << n) for _ in range(12))]
        for moduli in (DEFAULT_MODULI, MammalianModuli(255, 256, "at")):
            source = boolean._doubled(input_weights(table, n), moduli)
            _check(source, table, rows, moduli)


def test_the_emitted_size_is_linear() -> None:
    """Two slots a row past eight inputs, and the code less than a slot."""
    sizes = {n: len(boolean.slow_acv_mammalian(_dense(n))) for n in (3, 8, 12, 14)}
    assert sizes == {3: 509, 8: 3094, 12: 73678, 14: 272710}
    assert sizes[14] < 17 * 2**14


@pytest.mark.medium
def test_eleven_inputs_in_the_smaller_cells() -> None:
    table = _dense(11, 20261014)
    source = boolean.slow_acv_mammalian(table, cell_modulus=255, io_modulus=255)
    _check(source, table, (0, 1024, 2047), MammalianModuli(255, 255))


def test_explicit_default_moduli_preserve_generation() -> None:
    baseline = boolean.slow_acv_mammalian("01")
    boolean.slow_acv_mammalian("01", io_modulus=256)
    assert (
        boolean.slow_acv_mammalian("01", cell_modulus=256, io_modulus=255) == baseline
    )
    assert boolean.slow_acv_mammalian("01", leapfrog_resume="after") == baseline


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"cell_modulus": 254}, "cell_modulus must be 255 or 256"),
        ({"io_modulus": 254}, "io_modulus must be 255 or 256"),
        ({"leapfrog_resume": "during"}, "leapfrog_resume must be after or at"),
    ],
)
def test_generator_rejects_unverified_moduli(settings, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        boolean.slow_acv_mammalian("01", **settings)


def test_mammalian_uses_seed_sized_cells() -> None:
    """Every command starts on the SEED-sized lattice."""
    wrapped = _mammalian(
        "SEED SEED DIGEST ACCEPT LEAPFROG PRONOUNCE CONFLAGRATE SEED", 39
    )
    assert wrapped.split("\n") == [
        "SEED SEED DIGEST    ACCEPT    LEAPFROG",
        "PRONOUNCE CONFLAGRATE    SEED",
    ]
    for row in wrapped.split("\n"):
        assert all(match.start() % 5 == 0 for match in re.finditer(r"\S+", row))


def test_mammalian_hands_back_a_program_with_no_words() -> None:
    """The grid wrapper needs at least one token to size a row, so a
    whitespace-only program is returned as it came."""
    assert _mammalian("", 40) == ""
    assert _mammalian("   \n ", 40) == "   \n "


@pytest.mark.medium
@pytest.mark.parametrize("cell", [255, 256])
@pytest.mark.parametrize("io", [255, 256])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_print_array_is_independent_of_every_input(cell, io, bit) -> None:
    table = bit * 256
    settings = esolangs.Language("SLOW ACV MAMMALIAN").settings(
        cell_modulus=cell, io_modulus=io
    )
    program = esolangs.generate("SLOW ACV MAMMALIAN", table, settings=settings).source
    assert program.split().count("ACCEPT") == 8
    assert "LEAPFROG" not in program
    assert (
        _evaluate("SLOW ACV MAMMALIAN", program, inputs=8, settings=settings) == table
    )


@pytest.mark.parametrize("cell", [255, 256])
@pytest.mark.parametrize("io", [255, 256])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_print_array_still_consumes_the_whole_stream(cell, io, bit) -> None:

    settings = esolangs.Language("SLOW ACV MAMMALIAN").settings(
        cell_modulus=cell, io_modulus=io
    )
    for n in range(1, 13):
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate(
                "SLOW ACV MAMMALIAN", bit * (1 << n), settings=settings, **options
            ).source
            if not options:
                assert len(program) == 7 * n + 63 - 5 * int(bit)
            for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
                stream = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                machine = _Machine(program, stream, cell_modulus=cell, io_modulus=io)
                steps, _written = measure_run(machine, limit=n + 11)
                assert machine.halted
                assert steps == n + 11 - int(bit)
                assert machine.ptr == 5 + int(bit)
                assert machine.lst[machine.ptr] == (48 + int(bit),)
                assert stream.getvalue() == bit
                assert stream.input_char() == ord("Q")


def test_equal_cells_reach_the_global_minimum() -> None:
    for count in range(1, 33):
        program = " ".join(["1111"] * count)
        balanced = _balance_mammalian(program)
        optimum = min(
            (_mammalian(program, width) for width in range(1, len(program) + 1)),
            key=balance_score,
        )
        assert balance_score(balanced) == balance_score(optimum)


def test_balancing_an_empty_program_returns_it() -> None:
    assert _balance_mammalian("") == ""


@pytest.mark.medium
@pytest.mark.parametrize("io_modulus", [256])
@pytest.mark.parametrize("leapfrog_resume", ["after", "at"])
def test_symmetric_inputs_add_undoubled(io_modulus: int, leapfrog_resume: str) -> None:
    language = esolangs.Language("SLOW ACV MAMMALIAN")
    settings = language.settings(io_modulus=io_modulus, leapfrog_resume=leapfrog_resume)
    for table in (parity(8), "0" * 255 + "1"):
        # The Horner arm's inputs are one undoubled run.
        program = language.generate(table, settings=settings)
        assert len(program.source) == (634 if leapfrog_resume == "after" else 629)
        for row in (*(1 << count for count in range(8)), 0, 85, 170, 255):
            assert program.evaluate(row_bits(row, 8)).answer == table[row]
