"""Execute Unary's admitted sources and its uncapped tree construction."""

import itertools
from unittest.mock import patch

import pytest

import esolangs
from esolangs.languages.brainfuck.interpreter import _Machine as BFMachine
from esolangs.languages.unary.generator import _emit, unary
from esolangs.languages.unary.interpreter import _Machine, decode
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.support.generator_support import evaluate_generated


def _decoded(table: str) -> str:
    chunks = []
    _emit(table, len(table).bit_length() - 1, chunks.append)
    return "".join(chunks)


def _answer(machine: BFMachine | _Machine) -> tuple[str, int]:
    seen = set()
    for _ in range(10_000):
        if machine.halted:
            return "0", machine.input_position()
        state = machine.snapshot()
        if state in seen:
            return "1", machine.input_position()
        seen.add(state)
        machine.step()
    raise AssertionError("neither halt nor fixed cycle")


@pytest.mark.parametrize(
    "table", ["00", "01", "10", "11", pytest.param("0001", marks=pytest.mark.medium)]
)
def test_generated_sources_execute_every_row(table: str) -> None:
    if table == "01":
        from esolangs.languages.unary import generator

        with patch.object(
            generator, "_emit", side_effect=lambda _t, _n, emit: emit(",+[]")
        ):
            assert evaluate_generated("Unary", table) == "10"
    source = unary(table)
    assert decode(source) == _decoded(table)
    n = len(table).bit_length() - 1
    for row, expected in enumerate(table):
        bits = tuple((row >> shift) & 1 for shift in range(n - 1, -1, -1))
        machine = _Machine(source, ScriptedIO(esolangs.encode_inputs("Unary", bits)))
        assert _answer(machine) == (expected, n)
    if table == "0001":
        assert len(source) == 27_452_351


@pytest.mark.medium
def test_decoded_construction_exhaustive_through_three_inputs() -> None:
    for n in range(1, 4):
        for entries in itertools.product("01", repeat=1 << n):
            table = "".join(entries)
            code = _decoded(table)
            for row, expected in enumerate(table):
                stdin = "".join(
                    "\xff" if (row >> shift) & 1 else "\x00"
                    for shift in range(n - 1, -1, -1)
                )
                assert _answer(BFMachine(code, ScriptedIO(stdin))) == (expected, n)


@pytest.mark.parametrize("table", ["0110", "0" * 1023 + "1"])
def test_source_cap_refuses_before_materialization(table: str) -> None:
    with pytest.raises(esolangs.GeneratorCapError, match=r"cap|max-inputs"):
        unary(table)
    assert unary("01")  # Positive control: the cap does not refuse every build.
    if table == "0110":
        admitted = refused = 0
        for entries in itertools.product("01", repeat=4):
            candidate = "".join(entries)
            # Constants, a single input (possibly negated), or the AND chain
            # fit nine commands; a general two-input tree exceeds that budget.
            fits = (
                candidate[:2] == candidate[2:]
                or (candidate[0] == candidate[1] and candidate[2] == candidate[3])
                or candidate == "0001"
            )
            if fits:
                assert unary(candidate)
                admitted += 1
            else:
                with pytest.raises(
                    esolangs.GeneratorCapError, match=r"work cap.*7 of the 16 two-input"
                ):
                    unary(candidate)
                refused += 1
        assert (admitted, refused) == (7, 9)


@pytest.mark.medium
def test_compressed_budget_admits_nine_reads_but_blocks_raw_export() -> None:
    admitted, refused = construction_boundaries("Unary")["unrolled_input_cap"]
    with pytest.raises(esolangs.GeneratorCapError, match="max-inputs=9"):
        unary(refused.table())
    source = unary(admitted.table())
    assert len(source) == 230_087_533
    assert len(source.to_gzip()) == 223_664
    assert decode(source) == "," * 9
    for bit in ("\x00", "\xff"):
        assert _answer(_Machine(source, ScriptedIO(bit * 9))) == ("0", 9)
    with pytest.raises(esolangs.GeneratorCapError, match="raw text"):
        str(source)


def test_distribution_smoke_uses_an_admitted_table() -> None:
    from scripts.ci.release import _generator

    _generator("Unary", image_extra=False)


@pytest.mark.medium
@pytest.mark.parametrize("n", range(1, 7))
def test_constant_one_cycles_after_every_input(n: int) -> None:
    source = unary("1" * (1 << n))
    assert decode(source) == "," * n + "-[]"
    if n == 1:
        assert len(source) == 6_903
    if n == 6:
        assert len(source) == 230_087_415
    for stdin in ("\x00" * n, "\xff" * n, ("\x00\xff" * n)[:n]):
        io = ScriptedIO(stdin + "Q")
        assert _answer(_Machine(source, io)) == ("1", n)
        assert io.input_char() == ord("Q")


@pytest.mark.medium
def test_bound_generation_plan_reports_table_specific_support():
    from esolangs import Language, ProgramArtifact
    from esolangs.planning import Ready, Unsupported

    language = Language("Unary")
    plan = language.plan_generation("0000")
    assert isinstance(plan, Ready)
    with patch("esolangs.languages.unary.generator._emit", side_effect=AssertionError):
        supported = plan.build()
        assert plan.build() is supported
    assert isinstance(supported, ProgramArtifact)
    for bits in ([0, 0], [0, 1], [1, 0], [1, 1]):
        assert supported.evaluate(bits).answer == "0"
    refused = language.plan_generation("0110")
    assert isinstance(refused, Unsupported)
    assert "generation-work cap" in refused.reason


def test_cap_crossing_stops_before_building_the_residual_tree():
    from esolangs.languages.unary import generator

    with patch.object(
        generator, "_decision_body", wraps=generator._decision_body
    ) as body:
        for table in ("01101001", "0110"):
            with pytest.raises(esolangs.GeneratorCapError, match="generation-work cap"):
                unary(table)
        # Three reads and their moves cross the cap; two reach the tree.
        assert body.call_count == 1
        assert body.call_args.args[:2] == ("0110", 2)
