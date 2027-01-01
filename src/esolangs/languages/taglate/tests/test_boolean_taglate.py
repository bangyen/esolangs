"""Covers :mod:`esolangs.languages.taglate.generator`."""

from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs.languages.taglate import generator as boolean
from esolangs.languages.taglate.generator import _seed_commands
from esolangs.languages.taglate.wrapping import _taglate
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.event_io import count_steps
from tests.support.generator_support import (
    assert_saved_rows,
)
from tests.support.witness_tables import row_bits


def run_taglate(program: str, inputs: list[str]) -> str:

    return execute("Taglate", program, stdin="".join(inputs)).unwrap().output


@pytest.mark.medium
def test_resource_layouts_and_the_walk_answer() -> None:
    _check_resource_layouts()
    _check_walk()


def _check_walk() -> None:
    """The walk answers literal, wrapped and bootstrapped, up to 39 subtables."""
    from esolangs.languages.taglate.walk import walked_taglate
    from tests.support.witness_tables import mod3_narrow

    # One essential level narrower than the next, and an ignored first input.
    ignored = "0110100000010110" * 2
    for table in (mod3_narrow(9), ignored):
        program = walked_taglate(table)
        assert program is not None
        n = len(table).bit_length() - 1
        for source in (program, _taglate(boolean._bootstrapped(program), 7)):
            for combo in range(len(table)):
                bits = [str(b) for b in row_bits(combo, n)]
                assert run_taglate(source, bits) == table[combo]
    # 39 subtables at a level's most: the last names cell 38, ``}``; 40 decline.
    for wide in (39, 40):
        rows = [f"{k:06b}"[::-1] + "01" for k in range(wide)]
        table = "".join(rows[min(k, wide - 1)] for k in range(64))
        walk = walked_taglate(table)
        assert (walk is None) == (wide == 40)
        if walk is not None:
            assert max(c for c in walk if c.isascii()) == "}"
            assert max(walk) == "\U00020001"
            assert "\U00020000" in walk
            for combo in range(0, 512, 7):
                bits = [str(b) for b in row_bits(combo, 9)]
                assert run_taglate(walk, bits) == table[combo]
    # Positive control: one count too few laps, and a dropped cell goes astray.
    program = walked_taglate(ignored)
    assert program is not None
    cut = program.replace("gyjf", "gyje", 1)
    got = [run_taglate(cut, [str(b) for b in row_bits(c, 5)]) for c in range(32)]
    assert "".join(got) != ignored


class TestTaglate:
    def test_three_inputs_of_five_are_built_over_three(self) -> None:
        """A dependency set of three in n=5 is built over three inputs."""
        table = "".join(bit * 4 for bit in "01101001")
        program = boolean.taglate(table)
        assert len(program) == 38
        for combo in range(32):
            bits = [str((combo >> shift) & 1) for shift in (4, 3, 2, 1, 0)]
            assert run_taglate(program, bits) == table[combo], bits


@pytest.mark.medium
@pytest.mark.parametrize("width", [1, 7, 19])
def test_narrow_seed_truth_tables(width: int) -> None:
    """Bootstrapping leaves the original seed and input consumption intact."""
    if width == 1:
        language = esolangs.Language("Taglate")
        for witness in construction_boundaries(language.name)[
            "seed_bootstrap_width_floor"
        ]:
            table = witness.table()
            seed_width = len(language.generate(table).source.partition("\n")[0])
            for columns in (seed_width - 1, seed_width):
                with patch.object(
                    boolean, "_bootstrapped", wraps=boolean._bootstrapped
                ) as boot:
                    artifact = language.generate(table, width=columns)
                assert bool(boot.call_count) == (columns < seed_width)
                assert_saved_rows(language, artifact, table, range(len(table)))

    tables = [f"{value:02b}" for value in range(4)]
    tables += [f"{value:04b}" for value in range(16)]
    tables += ["10010110", "00000001", "0000000000000001"]
    for table in tables:
        n = (len(table) - 1).bit_length()
        program = boolean.taglate(table, width=width)
        assert max(map(len, program.splitlines())) <= width
        for combo in range(len(table)):
            bits = [str((combo >> shift) & 1) for shift in range(n - 1, -1, -1)]
            assert run_taglate(program, bits) == table[combo]


@pytest.mark.medium
@pytest.mark.parametrize("count", [20, 70, 262, 1030])
def test_seed_bootstrap_exact_queue(count: int) -> None:
    """Multiple URL layers initialize the exact FIFO without any input."""
    from esolangs.languages.taglate.interpreter import _advance, _match, _tokens

    seed = "1" + "0" * (count - 2) + "1"
    tokens = _tokens(_seed_commands(seed))
    match = _match(tokens)
    state = ((), 0)
    for token in tokens:
        state = _advance(state, token, match)
    assert state[0] == tuple(map(ord, seed))


def test_taglate_needs_a_seed_and_commands_below_it() -> None:
    assert _taglate("seed-only", 40) == "seed-only"


def _check_resource_layouts() -> None:
    from esolangs.languages.taglate.interpreter import _Machine
    from esolangs.languages.taglate.tests.resource_witnesses import resource_tables

    for n in (1, 2, 3, 4, 5):
        table = resource_tables(n)[-1]
        for options in ({}, {"width": 1}, {"balance": True}):
            program = str(esolangs.generate("Taglate", table, **options).source)
            row = (1 << n) - 4 if n >= 2 else 0
            io = ScriptedIO(f"{row:0{n}b}!")
            machine = _Machine(program.splitlines(), io)
            count_steps(machine, 1_000_000)
            assert io.getvalue() == table[row]
            assert io.reads == n
            assert io.input_char() == ord("!")


@pytest.mark.medium
def test_dense_tables_keep_a_byte_a_character() -> None:
    """A selection's constants past the 256 leaf values give way to packed leaves."""
    from esolangs.generation.projection import readings
    from tests.support.witness_tables import dense

    table = dense(14)
    program = boolean.taglate(table)
    assert boolean._symbols(program) <= boolean._MOST_SYMBOLS
    # Positive control: the selection itself is over the cap here.
    used = readings(table, 14)[-1]
    selected = boolean._selected(table, used, 14)
    assert selected is not None
    assert boolean._symbols(selected) > boolean._MOST_SYMBOLS
