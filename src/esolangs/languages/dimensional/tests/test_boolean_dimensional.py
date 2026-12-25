"""Dimensional generator tests."""

import random
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run
from esolangs.generation.reflow import wrap_program
from esolangs.languages.dimensional import generator as boolean
from esolangs.languages.dimensional.generator import dimensional
from esolangs.languages.dimensional.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_saved_rows,
    constant_programs,
)
from tests.support.witness_tables import witnesses

run_dimensional = _runner("dimensional", newline=True)


@pytest.mark.parametrize("n", [1, 2, 8])
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_reads_into_scratch_and_prints_a_fresh_literal(
    n: int, bit: str
) -> None:
    if n == 1 and bit == "0":
        _check_constants()
    table = bit * (1 << n)
    programs = [
        esolangs.generate("Dimensional", table, width=w).source for w in (None, 1, 20)
    ]
    programs.append(esolangs.generate("Dimensional", table, balance=True).source)
    for program in programs:
        for row in range(1 << n):
            io = ScriptedIO("\n".join(f"{row:0{n}b}") + "\nextra")
            machine = _Machine(program, io)
            for _ in range(1000):
                if machine.halted:
                    break
                machine.step()
            assert machine.halted
            assert (io.getvalue(), io.reads) == (bit, n)


@pytest.mark.medium
def test_bare_axis_leaves_execute_all_small_tables() -> None:
    language = esolangs.Language("dimensional")
    cases = construction_boundaries(language.name)["width_one_bare_axis_cutoff"]
    for witness in cases:
        table = witness.table()
        with patch.object(
            boolean, "_dimensional_bare", wraps=boolean._dimensional_bare
        ) as route:
            artifact = language.generate(table, width=1)
        assert route.call_count == int(witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    for n in range(1, 4):
        for table in witnesses(n):
            program = esolangs.generate("Dimensional", table, width=1).source
            assert max(map(len, program.splitlines())) == (1 if n <= 2 else 2)
            for row, expected in enumerate(table):
                io = ScriptedIO("\n".join(format(row, f"0{n}b")))
                machine = _Machine(program, io)
                for _ in range(10_000):
                    if machine.halted:
                        break
                    machine.step()
                assert machine.halted
                assert (io.getvalue(), io.reads) == (expected, n)
    # Ignored inputs paint nothing: 0011 ignores the second, 0101 the first.
    xor = len(dimensional("0110", 1))
    assert len(dimensional("0011", 1)) < xor
    assert len(dimensional("0101", 1)) < xor


@pytest.mark.parametrize("width", [None, 2, 3, 8, 80])
def test_other_widths_preserve_the_established_build(width: int | None) -> None:
    for table in ("00", "11", "0110", "0001", "10010110"):
        assert dimensional(table, width) == wrap_program(
            dimensional(table), "dimensional", width
        )


@pytest.mark.parametrize("n", [4, 6])
def test_larger_tables_keep_the_established_index(n: int) -> None:
    if n == 4:
        _check_first_essential_read()
    table = "".join(str((row * 73 + row // 3) & 1) for row in range(1 << n))
    program = esolangs.generate("Dimensional", table, width=1).source
    for row in (0, 1, len(table) // 2, len(table) - 1):
        io = ScriptedIO("\n".join(format(row, f"0{n}b")))
        machine = _Machine(program, io)
        for _ in range(50_000):
            if machine.halted:
                break
            machine.step()
        assert machine.halted
        assert (io.getvalue(), io.reads) == (table[row], n)

    if n == 6:
        _check_coordinate_route()


def _check_coordinate_route() -> None:
    from random import Random

    n = 11
    table = f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"
    for width in (None, 1):
        program = boolean.dimensional(table, width)
        assert len("".join(program.split())) == 1435
        assert "d>{!" in "".join(program.split())
        for row in (0, 1, 511, 1024, 2047):
            io = ScriptedIO("\n".join(f"{row:0{n}b}"))
            machine = _Machine(program, io)
            for _ in range(10_000):
                if machine.halted:
                    break
                machine.step()
            assert machine.halted
            assert (io.getvalue(), io.reads) == (table[row], n)


def _wide(core: str, n: int, live: list[int]) -> str:
    """The table of ``n`` inputs that reads ``core`` at the inputs ``live``."""
    return "".join(
        core[int("".join(str(row >> n - 1 - i & 1) for i in live), 2)]
        for row in range(1 << n)
    )


def _answers(program: str, table: str, rows: list[int]) -> None:
    """Every row answers and reads its inputs and no more."""
    n = len(table).bit_length() - 1
    for row in rows:
        io = ReadFirstIO("\n".join(f"{row:0{n}b}") + "\n7\n", expected=n)
        machine = _Machine(program, io)
        count_steps(machine, 50_000)
        assert (io.getvalue(), io.past_end, io.input_num()) == (table[row], 0, 7)


@pytest.mark.parametrize(
    ("n", "live"),
    [
        (3, [0, 1, 2]),
        (5, [0, 1, 2, 3, 4]),
        (6, [1, 3, 4]),
        (7, [0, 2, 3, 5]),
        (12, [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11]),
        (12, [*range(11)]),
    ],
)
def test_a_byte_holds_eight_entries(n: int, live: list[int]) -> None:
    """Ignored inputs anywhere, and the guards from eleven live ones."""
    rng = random.Random(n)
    m = len(live)
    core = f"{rng.getrandbits(1 << m):0{1 << m}b}"
    skips = ["d" * (b - a - 1) for a, b in zip([-1, *live], [*live, n], strict=True)]
    program = boolean._packed(core, skips)
    assert program is not None
    assert boolean._HALVE in program
    assert ("}{1!1" in program) == (m == 11)
    table = _wide(core, n, live)
    _answers(program, table, rng.sample(range(1 << n), min(16, 1 << n)))
    assert boolean._packed("0110", ["", "", ""]) is None


@pytest.mark.parametrize("name", ["majority", "parity", "residue"])
def test_inputs_of_one_weight_step_along_their_sum(name: str) -> None:
    """Of either sign, and with ignored inputs before, between and after."""
    rule = {
        "majority": lambda row: row.bit_count() > 2,
        "parity": lambda row: row.bit_count() & 1,
        "residue": lambda row: row % 3 == 0,
    }[name]
    core = "".join(str(int(rule(row))) for row in range(1 << 4))
    program = boolean._summed(core, ["d", "", "d", "", "d"])
    assert program is not None
    _answers(program, _wide(core, 7, [1, 2, 4, 5]), [*range(1 << 7)])
    # The inputs of a comparison weigh by their places.
    assert boolean._summed("0000100011001110", [""] * 5) is None


class TestDimensional:
    def test_the_tree_gives_way_to_bytes(self) -> None:
        language = esolangs.Language("Dimensional")
        for witness in construction_boundaries("Dimensional")["tree_to_byte_lookup"]:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            assert (boolean._HALVE in artifact.source) == (n == 4)
            assert_saved_rows(language, artifact, table, range(len(table)))

    def test_a_sparse_table_with_trailing_zeros_executes(self) -> None:
        """Trailing zeros are painted like any other run; every row answers."""
        table = "0" * 9 + "1" + "0" * 6
        program = esolangs.generate("Dimensional", table).source
        for row, expected in enumerate(table):
            stdin = "\n".join(format(row, "04b"))
            assert (
                run(
                    "Dimensional",
                    program,
                    stdin=stdin,
                    limits=esolangs.ExecutionLimits(max_steps=10_000),
                )
                .unwrap()
                .output
                == expected
            )

    def test_scales_beyond_the_old_reference_cap(self) -> None:
        """The v3.0 interpreter's unbounded cells lift the old n <= 12 cap."""
        program = boolean.dimensional("0" * 4095 + "1")
        got = run_dimensional(program, ["1"] * 12)
        assert got == "1"


@pytest.mark.parametrize(
    ("program", "token"),
    [
        ("+=30.", "=30"),
        ("+:x.", ":x"),
        ("+>~3.", ">~3"),
        ("+!12.", "!12"),
        ("+?7.", "?7"),
        ("+$4.", "$4"),
        ("+{2}.", "{2"),
    ],
)
def test_dimensional_keeps_every_operand_with_its_command(
    program: str, token: str
) -> None:
    """A break inside any of these changes what the program does."""
    assert token in wrap_program(program, "dimensional", 1).split("\n")


@pytest.mark.medium
@pytest.mark.parametrize("kind", ["parity", "sparse"])
def test_fourteen_input_lookup_stays_within_step_cap(kind: str) -> None:
    n = 14
    size = 1 << n
    table = (
        "".join(str(row.bit_count() & 1) for row in range(size))
        if kind == "parity"
        else "0" * (size - 1) + "1"
    )
    program = dimensional(table)
    for row in (0, size // 3, size - 1):
        io = ScriptedIO("\n".join(format(row, f"0{n}b")) + "\n")
        machine = _Machine(program, io)
        for _ in range(200_000):
            if machine.halted:
                break
            machine.step()
        assert machine.halted
        assert (io.getvalue(), io.reads) == (table[row], n)


def _check_constants() -> None:
    for n, bit, options, program in constant_programs("Dimensional", range(1, 13)):
        if not options:
            assert len(program) == n + 3
        if options == {"width": 1}:
            assert max(map(len, program.splitlines())) == (1 if n <= 2 else 2)
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs(
                "Dimensional", list(map(int, f"{row:0{n}b}"))
            )
            io = ReadFirstIO(stdin + "\n7\n", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 1999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_num() == 7
            if not options:
                assert steps == n + 2
            assert (
                written.bits == 6 + len(program).bit_length() + (2 * n - 1).bit_length()
            )


def _check_first_essential_read() -> None:
    """Ignored prefixes preserve zero coordinates before the first indexed read."""
    for selected in ((0, 1, 6), (2, 4, 6), (0, 3, 5)):
        table = "".join(
            "00110110"[
                sum(
                    ((row >> (6 - position)) & 1) << (2 - bit)
                    for bit, position in enumerate(selected)
                )
            ]
            for row in range(128)
        )
        programs = [
            esolangs.generate("Dimensional", table).source,
            esolangs.generate("Dimensional", table, width=1).source,
            esolangs.generate("Dimensional", table, balance=True).source,
        ]
        for program in programs:
            for row in (0, 1, 21, 63, 127):
                io = ReadFirstIO(" ".join(f"{row:07b}") + " 7", expected=7)
                machine = _Machine(program, io)
                for _ in range(10_000):
                    if machine.halted:
                        break
                    machine.step()
                assert machine.halted
                assert io.getvalue() == table[row]
                assert io.reads == 7
                assert io.past_end == 0
                assert io.input_num() == 7
