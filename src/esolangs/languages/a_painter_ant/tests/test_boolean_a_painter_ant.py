"""Covers :mod:`esolangs.languages.a_painter_ant.generator` and the trace it
reads."""

from itertools import product
from math import log2
from random import Random
from unittest.mock import patch

import pytest

import esolangs
from esolangs._bindings import TEMPLATE_CHAR, runs
from esolangs.generation.template import layout_fragments
from esolangs.languages.a_painter_ant import generator as boolean
from esolangs.languages.a_painter_ant.descriptor import PAIR
from esolangs.languages.a_painter_ant.folded import folded
from esolangs.languages.a_painter_ant.generator import a_painter_ant
from esolangs.languages.a_painter_ant.interpreter import _Machine
from esolangs.languages.a_painter_ant.interpreter import run as run_a_painter_ant
from esolangs.languages.a_painter_ant.proof_formulas import folded_overhead
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.proofs._locality import worst_commands
from tests.support.evaluation import _evaluate
from tests.support.generator_support import assert_saved_rows
from tests.support.witness_tables import parity as _parity


@pytest.mark.medium
def test_short_corridor_rebinds_a_prefix_block() -> None:
    rng = Random(1847)
    middle = "".join(rng.choice("01") for _ in range(256))[96:128]
    table = "0" * 96 + middle + "0" * 128
    language = esolangs.Language("A Painter Ant")
    artifact = language.generate(table)
    assert isinstance(artifact, esolangs.TemplateArtifact)
    assert artifact.bindings.setters[:3] == (PAIR, PAIR[::-1], PAIR[::-1])
    assert len(artifact.source) == 429 < len(a_painter_ant(table))
    assert_saved_rows(language, artifact, table, range(len(table)))


def _check_bound_uses_significant_characters() -> None:
    import tomllib

    from checks.certification.resource_description import parse_descriptions
    from checks.certification.resource_evidence import PACKAGES, parse_bounds

    path = PACKAGES / "a_painter_ant" / "language.toml"
    evidence = tomllib.loads(path.read_text())["resource_evidence"]
    name, source = "A Painter Ant", "a\t b\r\nc"
    assert parse_bounds(name, evidence)["execution"].formula(2, source) == 6
    assert "2S" in parse_descriptions(evidence).execution.clause
    evidence["execution"]["expression"] = "3S"
    assert parse_bounds(name, evidence)["execution"].formula(2, source) == 9
    assert "3S" in parse_descriptions(evidence).execution.clause


def _instantiate_apa(template: str, bits: list[int]) -> str:
    """Bind native source with explicitly declared setters."""
    bindings = esolangs.TemplateBindings(setters=(PAIR,) * len(bits))
    artifact = esolangs.TemplateArtifact(
        template,
        "A Painter Ant",
        bindings,
        spans=tuple(runs(template, bindings.char, bindings.setters)),
    )
    return esolangs.Language("A Painter Ant").instantiate(artifact, bits).source


_MOVE = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}


def _landing_after(program: str, cycles: int = 6) -> int:
    """Landing cell colour (1 white, 0 black) after ``cycles`` cycles."""
    prog = [c for c in program if not c.isspace()]
    grid: dict[tuple[int, int], int] = {}
    x = y = 0
    for _ in range(cycles):
        for command in prog:
            if command == "p":
                grid[(x, y)] = 0
            elif command == "P":
                grid[(x, y)] = 1
            else:
                dx, dy = _MOVE[command.lower()]
                if (grid.get((x + dx, y + dy), 0) == 1) == command.isupper():
                    x += dx
                    y += dy
    return grid.get((x, y), 0)


def _check(table: str, bits: list[int]) -> int:
    return _landing_after(_instantiate_apa(a_painter_ant(table), bits))


# 2.0s over 45 tests: runs the generated program.
@pytest.mark.medium
class TestAPainterAnt:
    """The A Painter Ant generator: a no-I/O grid language, parameterized."""

    def test_tables_are_exact(self) -> None:
        """Every table at arity 1-3, and wide tables at 4-6, are exact."""
        language = esolangs.Language("A Painter Ant")
        cases = construction_boundaries(language.name)[
            "near_unanimity_mirror_admission"
        ]
        for witness in cases:
            table = witness.table()
            with patch.object(
                boolean, "_westward_flipped", wraps=boolean._westward_flipped
            ) as mirror:
                artifact = language.generate(table)
            assert mirror.call_count == (2 if witness.rule == "majority" else 0)
            assert_saved_rows(language, artifact, table, range(len(table)))

        _check_near_unanimity()
        _check_bound_uses_significant_characters()
        for n in (1, 2):
            for value in range(1 << (1 << n)):
                table = format(value, f"0{1 << n}b")
                for row in range(1 << n):
                    bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
                    assert _check(table, bits) == int(table[row]), (table, bits)
        for table in ("00000001", "01101001"):
            for combo in product([0, 1], repeat=3):
                index = combo[0] * 4 + combo[1] * 2 + combo[2]
                assert _check(table, list(combo)) == int(table[index]), (table, combo)
        wide = {
            4: ["0110100110010110", "1111111111111111"],
            5: ["00000000000000000000000000000001"],
            6: ["".join(str((r.bit_count() ^ (r >> 2)) & 1) for r in range(64))],
        }
        for n, tables in wide.items():
            for table in tables:
                for row in range(1 << n):
                    bits = [(row >> (n - 1 - k)) & 1 for k in range(n)]
                    assert _check(table, bits) == int(table[row]), (n, table, bits)

        _check_coordinate_witness()

    def test_template_shape_and_fill(self) -> None:
        """One run per input, filled per bit; zeros are never painted ``P``."""
        template = a_painter_ant("0110")
        assert PAIR == ("n", "N")
        assert "{X" not in template
        assert template.count(TEMPLATE_CHAR) == 2
        assert len(runs(template, TEMPLATE_CHAR, (PAIR,) * 2)) == 2
        assert _instantiate_apa(template, [1, 1]) == template.replace(
            TEMPLATE_CHAR, "N"
        )
        mixed = template.replace(TEMPLATE_CHAR, "n", 1).replace(TEMPLATE_CHAR, "N")
        assert _instantiate_apa(template, [0, 1]) == mixed
        assert "p" not in _instantiate_apa(template, [1, 1])
        # Input i's run is followed by 2**(n-1-i) E's and SN; the corridor
        assert a_painter_ant(_parity(3)).split(TEMPLATE_CHAR)[1:] == [
            "E" * 4 + "SN",
            "E" * 2 + "SN",
            "E" * 1 + "SNs",
        ]
        assert a_painter_ant("0111").split(TEMPLATE_CHAR)[0].startswith("NEP")


@pytest.mark.medium
@pytest.mark.parametrize("bit", ["0", "1"])
def test_constant_roots_keep_one_origin(bit: str) -> None:
    if bit == "0":
        _check_constants()
    """A constant table restores each input to one white origin, then leaves it."""
    table = bit * 8
    assert a_painter_ant(table) == "P" + "$S" * 3 + ("p" if bit == "0" else "")
    for options in ({}, {"width": 40}, {"balance": True}):
        program = esolangs.generate("A Painter Ant", table, **options)
        assert _evaluate("A Painter Ant", program, inputs=3) == table


class TestAPainterAntTrace:
    """The A Painter Ant step tracer and cycle-stability checker."""

    def test_run_records_steps_screen_and_landings(self) -> None:
        from esolangs.languages.a_painter_ant.tests.a_painter_ant_trace import run

        outcome = run("nNPp", 1)
        assert [s.action for s in outcome.steps] == [
            "moved",
            "blocked",
            "paint_white",
            "paint_black",
        ]
        assert (outcome.steps[0].command, outcome.steps[0].index) == ("n", 0)
        assert outcome.steps[0].target == (0, -1)
        assert outcome.grid[(0, -1)] == 0
        assert outcome.position == (0, -1)
        assert [s.command for s in run("n n  P", 1).steps] == ["n", "n", "P"]
        assert run("nP", 3).landings == [(0, -1), (0, -2), (0, -3)]
        assert run("nP", 1).landing_colour() == 1
        with pytest.raises(ValueError, match="unknown instruction"):
            run("nPx", 1)

    def test_trace_agrees_with_the_interpreter(self) -> None:
        from esolangs.languages.a_painter_ant.tests.a_painter_ant_trace import (
            box,
            cycle_stable,
            first_divergence,
        )

        for value in range(16):
            table = format(value, "04b")
            for bits in product([0, 1], repeat=2):
                program = _instantiate_apa(a_painter_ant(table), list(bits))
                io = ScriptedIO()
                run_a_painter_ant(program, io)
                assert cycle_stable(program), (table, bits)
                assert box(program, 1) == io.getvalue().rstrip("\n"), (table, bits)
                if table == "0110":
                    assert first_divergence(program) is None
        assert not cycle_stable("nPn")
        assert not cycle_stable("Pn")
        divergence = first_divergence("nPn")  # cycle 2 moves outside the box
        assert divergence is not None
        assert (divergence.index, divergence.command) == (0, "n")


def _check_constants() -> None:
    for n in range(1, 13):
        for bit in "01":
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("A Painter Ant", bit * (1 << n), **options)
                assert template.source.count("$") == n
                for bits in ([0] * n, [1] * n):
                    program = esolangs.Language("A Painter Ant").instantiate(
                        template, bits
                    )
                    io = ScriptedIO("7")
                    machine = _Machine(program.source, io)
                    for _ in machine.prog:
                        machine.step()
                    after = machine.snapshot()
                    for _ in machine.prog:
                        machine.step()
                    assert machine.snapshot() == after
                    assert (machine.x, machine.y) == (0, 0)
                    assert not io.getvalue()
                    machine.interrupt()
                    machine.step()
                    assert esolangs.read_answer("A Painter Ant", io.getvalue()) == bit
                    assert io.reads == 0
                    assert io.input_char() == ord("7")


def _check_coordinate_witness() -> None:
    from esolangs.languages.a_painter_ant.tests.resource_witnesses import (
        resource_tables,
    )

    n = 6
    table = resource_tables(n)[-1]
    template = a_painter_ant(table)
    assert len(template) == 295
    for row in (0, 1, 31, 32, 62, 63):
        source = _instantiate_apa(template, list(map(int, f"{row:0{n}b}")))
        machine = _Machine(source)
        written = WrittenState(machine.workspace_snapshot())
        for _ in machine.prog:
            machine.step()
            written.sample(machine.workspace_snapshot())
        after = machine.snapshot()
        for _ in machine.prog:
            machine.step()
            written.sample(machine.workspace_snapshot())
        assert machine.snapshot() == after
        # The scan's six-input workspace, the same on every row.
        assert written.bits <= 170
        assert machine.grid.get((machine.x, machine.y), 0) == int(table[row])


def _check_near_unanimity() -> None:
    from esolangs.languages.a_painter_ant import generator

    assert not hasattr(generator, "_near_unanimity")
    for n in (4, 5, 7, 8):
        plain = "".join(str(int(row.bit_count() >= n - 1)) for row in range(1 << n))
        for table in (plain, plain.translate(str.maketrans("01", "10"))):
            for options in ({}, {"width": 1}, {"balance": True}):
                template = esolangs.generate("A Painter Ant", table, **options)
                assert template.source.count("$") == n
                for row in range(1 << n):
                    bits = [(row >> (n - 1 - i)) & 1 for i in range(n)]
                    source = esolangs.Language("A Painter Ant").instantiate(
                        template, bits
                    )
                    io = ScriptedIO("Q")
                    machine = _Machine(source.source, io)
                    written = (
                        WrittenState(machine.workspace_snapshot()) if row == 0 else None
                    )
                    for _ in machine.prog:
                        machine.step()
                        if written:
                            written.sample(machine.workspace_snapshot())
                    after = machine.snapshot()
                    for _ in machine.prog:
                        machine.step()
                        if written:
                            written.sample(machine.workspace_snapshot())
                    assert machine.snapshot() == after
                    if written:
                        bound = 2 * (n + 1) * (1 << n) + 3
                        assert (
                            written.bits
                            <= bound + (len(source.source) - 1).bit_length()
                        )
                    machine.interrupt()
                    machine.step()
                    assert (
                        esolangs.read_answer("A Painter Ant", io.getvalue())
                        == table[row]
                    )
                    assert io.reads == 0
                    assert io.input_char() == ord("Q")


@pytest.mark.parametrize("marked", ["0", "1"])
def test_folded_scan_rests_on_every_answer(marked: str) -> None:
    """Every row lands in one pass and stays; flipped tables must fail."""
    rng = Random(1847)
    for n in (3, 4, 5, 6):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        for idle in (None, 0, n - 1):
            weights = [1 << i for i in reversed(range(n))]
            if idle is not None:
                weights.insert(idle, 0)
            parts = folded(table, weights, boolean._INPUT, marked=marked)
            source = layout_fragments(parts).source
            assert source.count(TEMPLATE_CHAR) == len(weights)
            for row in range(1 << n):
                bits = list(map(int, f"{row:0{n}b}"))
                if idle is not None:
                    bits.insert(idle, row & 1)
                program = _instantiate_apa(source, bits)
                landings = {_landing_after(program, cycles) for cycles in (1, 2, 5)}
                assert landings == {int(table[row])}, (n, idle, row)


def test_folded_scan_ships_from_seven_inputs() -> None:
    """Its length is the proof's overhead, the steps and the rarer bit."""
    for n in (6, 7, 8, 9):
        size = len(a_painter_ant(_parity(n)))
        fold = folded_overhead(n) + 3 * (1 << n) // 2
        assert size == min(fold, 3 * (1 << n) + 11 * n + 37)
        assert (size == fold) == (n >= 7)


# n=8 measures 12 tables x 256 rows of VM execution (6.8s serial here,
# 5.8s on CI), so it is medium; n=4 is 0.07s.
@pytest.mark.parametrize("n", [4, pytest.param(8, marks=pytest.mark.medium)])
def test_worst_sampled_table_meets_the_locality_floor(n: int) -> None:
    """Some table needs it: one of ten letters a command."""
    t = 1 << n
    assert worst_commands("A Painter Ant", n) >= t / log2(10)
