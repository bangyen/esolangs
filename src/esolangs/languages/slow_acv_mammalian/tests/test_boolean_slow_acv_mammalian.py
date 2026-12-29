"""Covers :mod:`esolangs.languages.slow_acv_mammalian.generator`."""

import random
from itertools import product

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.languages.slow_acv_mammalian import generator as boolean
from esolangs.languages.slow_acv_mammalian._dispatch import dispatched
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


@pytest.mark.medium
@pytest.mark.parametrize(("n", "io"), [(14, 255), (15, 256)])
def test_no_input_pops_more_cells_than_the_zeros_before_it(n: int, io: int) -> None:
    """The least arities where the pops ran past the zeros into the sum."""
    moduli = MammalianModuli(256, io)
    table = _dense(n)
    source = boolean._doubled(input_weights(table, n), moduli)
    rows = random.Random(n).sample(range(1 << n - 1, 1 << n), 8)
    _check(source, table, [0, *rows], moduli)


@pytest.mark.medium
@pytest.mark.parametrize("used", [[0, 1, 2], [1, 2, 3, 5], [*range(8)], [*range(10)]])
def test_the_seed_count_finds_what_it_needs_after_the_table(used: list[int]) -> None:
    """At the jump array 2 ends in 48, and a sum past every length holds SPRINT."""
    n = used[-1] + 1
    source = boolean._doubled(
        input_weights(_on(used, n, _dense(len(used))), n), DEFAULT_MODULI
    )
    # Every set of the inputs past the eighth, which add a pool or go to another array.
    high = range(1 << max(len(used) - 8, 0))
    for row in {bits << 1 | low for bits in high for low in (0, 1, (1 << n) - 2)}:
        machine = _Machine(source, ScriptedIO(f"{row:0{n}b}"))
        while machine.tokens[machine.ind] != "LEAPFROG":
            machine.step()
        assert machine.lst[2][1:] == (3, 6, 12, 24, 48)
        assert machine.ptr == 0
        assert machine.acc >= len(machine.lst[0])
        while machine.tokens[machine.ind] != "FISSION":
            machine.step()
        cells = machine.lst[0]
        assert cells[(len(cells) - 1) // 2] in (0, 1)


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


def test_mammalian_hands_back_a_program_with_no_words() -> None:
    """The grid wrapper needs at least one token to size a row, so a
    whitespace-only program is returned as it came."""
    assert _mammalian("", 40) == ""
    assert _mammalian("   \n ", 40) == "   \n "


def test_balancing_an_empty_program_returns_it() -> None:
    assert _balance_mammalian("") == ""


@pytest.mark.medium
@pytest.mark.parametrize("io_modulus", [256])
@pytest.mark.parametrize("leapfrog_resume", ["after", "at"])
def test_symmetric_inputs_add_undoubled(io_modulus: int, leapfrog_resume: str) -> None:
    language = esolangs.Language("SLOW ACV MAMMALIAN")
    settings = language.settings(io_modulus=io_modulus, leapfrog_resume=leapfrog_resume)
    sizes = {"after": (426, 442), "at": (428, 440)}[leapfrog_resume]
    for table, size in zip((parity(8), "0" * 255 + "1"), sizes, strict=True):
        # The Horner arm's inputs are one undoubled run.
        program = language.generate(table, settings=settings)
        assert len(program.source) == size
        for row in (*(1 << count for count in range(8)), 0, 85, 170, 255):
            assert program.evaluate(row_bits(row, 8)).answer == table[row]


@pytest.mark.parametrize("n", [10, 11, 12])
def test_the_three_jumps_place_every_high_block(n: int) -> None:
    """Each block's first and last rows, and a sparse table's ones, print their bit."""
    rng = random.Random(n)
    sparse = "".join("1" if rng.random() < 1 / 64 else "0" for _ in range(1 << n))
    for table in (_dense(n), sparse):
        source = dispatched(table, n, DEFAULT_MODULI)
        assert source is not None
        blocks = range(0, 1 << n, 256)
        ones = [row for row, bit in enumerate(table) if bit == "1"][:8]
        rows = {*blocks, *(row + 255 for row in blocks), *ones, (1 << n) // 3}
        _check(source, table, sorted(rows))


def test_the_three_jumps_serve_the_default_dialect_alone() -> None:
    """Elsewhere, and from 13 inputs, the other routes are raced without it."""
    table = _dense(10)
    others = [moduli for moduli in DIALECTS if moduli != DEFAULT_MODULI]
    assert all(dispatched(table, 10, moduli) is None for moduli in others)
    assert dispatched(_dense(13), 13, DEFAULT_MODULI) is None
    assert len(boolean.slow_acv_mammalian(table)) == len(
        dispatched(table, 10, DEFAULT_MODULI) or ""
    )
