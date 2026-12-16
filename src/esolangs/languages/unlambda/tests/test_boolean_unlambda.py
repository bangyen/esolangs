"""unlambda generator tests."""

import pytest

import esolangs
from esolangs.generation.helpers import _validate_truth_table
from esolangs.languages.unlambda import generator as boolean
from esolangs.languages.unlambda.generator import _READ, _leaf, unlambda
from esolangs.languages.unlambda.tests.five_size import (
    prove_five_input_upper_bound,
    prove_six_input_upper_bound,
)
from esolangs.languages.unlambda.tests.resource_witnesses import (
    _SIX_1020,
    FIVE_INPUT_SIZE_WITNESS,
    SEVEN_INPUT_SIZE_WITNESS,
    _large_size_witness,
    _size_palette,
)
from scripts.benchmark import WrittenState
from tests.generators.plain_oracles import separated_tree_text
from tests.generators.reader_support import (
    _read_answers,
    assert_emissions_grow_by_a_line,
)
from tests.generators.sample_tables import five_input_sample
from tests.proofs.test_scaling_formulas import check_exhaustive_four_input_size
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import constant_programs, verify_generated


@pytest.mark.medium  # both builds of 456 tables: 0.95s alone
def test_unlambda_binds_repeated_subtrees_and_skips_equal_halves() -> None:
    """Share-taking nodes cut both totals and lengthen no table."""

    assert_analysis_complement("Unlambda", "SubtreeDiagram")
    _check_constants(range(5, 13))
    three = [format(value, "08b") for value in range(256)]
    assert boolean.unlambda("01101001") == (
        "``@`d`k``s``?0i`d`@`d`k``s``?1ii``?0i`d`@`d`k`|``si`kv"
        "``?1i`d`@`d`k``s``?0ii``?1i`d`@`d`k`|``si`kv"
        "`d`@`d`k``s``?0i``s.1e.0"
    )
    for tables, before, after in (
        (three, 38270, 25379),
        (five_input_sample(), 136014, 83164),
    ):
        plain = [len(unlambda_plain(table)) for table in tables]
        shared = [len(boolean.unlambda(table)) for table in tables]
        assert (sum(plain), sum(shared)) == (before, after)
        assert all(s <= p for s, p in zip(shared, plain, strict=True))
    for table in five_input_sample()[::10]:
        for expected, answer in zip(
            table, _read_answers("unlambda", table), strict=True
        ):
            assert answer == (expected, 5)
    for n in (4, 6):
        for value in (0x6996, 0x1234ABCD5678EF01):
            table = format(value % 2**2**n, f"0{2**n}b")
            assert verify_generated("Unlambda", table), table

    _check_bounded_share()


def _check_bounded_share() -> None:
    from unittest import mock

    from esolangs.languages.unlambda import generator
    from esolangs.languages.unlambda.interpreter import _Machine
    from esolangs.languages.unlambda.tests.formulas import workspace_terms

    n = 11
    table = "".join(str(int(row.bit_count() >= 6)) for row in range(1 << n))
    # The pair list (3,304 chars) ships here; the bound share is its rival's.
    with mock.patch.object(generator, "_LIST_MIN", n + 1):
        program = unlambda(table)
    assert len(program) == 8619
    assert workspace_terms(n, program)["S"] == 512
    for row in (0, 341, 1023, 1024, 2047):
        stdin = esolangs.encode_inputs("Unlambda", list(map(int, f"{row:0{n}b}")))
        io = ReadFirstIO(stdin + "7", expected=n)
        count_steps(_Machine(program, io), 10000)
        assert io.getvalue() == table[row]
        assert io.past_end == 0
        assert io.input_char() == ord("7")


def test_folding_shortens_a_constant_table() -> None:
    """A table whose rows agree collapses below one that folds nothing."""
    _check_constants(range(1, 5))
    assert len(unlambda("00000000")) < len(unlambda("01101001"))


def test_the_plain_tree_grows_by_a_line() -> None:
    """The shipped build folds and shares subtrees, so the plain tree is measured."""

    assert_emissions_grow_by_a_line(unlambda_plain)


def unlambda_plain(truth_table: str) -> str:
    """Return the unshared tree of forced promises, ``29T - 25`` at most."""
    n = _validate_truth_table(truth_table)
    return separated_tree_text(
        truth_table,
        lambda level, row: _leaf(n, level, truth_table[row]),
        head=_READ + "````k`?1i```?0i`d",
        between="v`d",
        close="v",
    )


def _check_constants(arities: range) -> None:
    from checks.certification.resource_evidence import resource_bounds
    from esolangs.languages.unlambda.interpreter import _Machine

    _workspace = resource_bounds("Unlambda")["workspace"].formula

    for n, bit, options, program in constant_programs("Unlambda", arities):
        if not options:
            assert len(program) == 4 * n + 2
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs("Unlambda", list(map(int, f"{row:0{n}b}")))
            io = ReadFirstIO(stdin + "7", expected=n)
            machine = _Machine(program, io)
            written = WrittenState(machine.workspace_snapshot())
            steps = count_steps(machine, 999, written=written)
            assert io.getvalue() == bit
            assert io.past_end == 0
            assert io.input_char() == ord("7")
            if not options:
                assert steps == 14 * n + 2
                assert written.bits == _workspace(n, program)


@pytest.mark.slow
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("Unlambda")


@pytest.mark.medium
def test_five_input_size_ceiling() -> None:
    prove_five_input_upper_bound()
    program = esolangs.generate("Unlambda", FIVE_INPUT_SIZE_WITNESS)
    assert len(program.source) == 498
    assert _evaluate("Unlambda", program, inputs=5) == FIVE_INPUT_SIZE_WITNESS


@pytest.mark.medium
def test_six_input_size_ceiling() -> None:
    prove_six_input_upper_bound()
    program = esolangs.generate("Unlambda", _SIX_1020)
    assert len(program.source) == 794
    assert _evaluate("Unlambda", program, inputs=6) == _SIX_1020
    program = esolangs.generate("Unlambda", SEVEN_INPUT_SIZE_WITNESS)
    assert len(program.source) == 654
    assert _evaluate("Unlambda", program, inputs=7) == SEVEN_INPUT_SIZE_WITNESS
    _check_pair_tree_cutoff()


def test_size_palette_has_distinct_six_input_blocks() -> None:
    blocks = {
        table[start : start + 64]
        for color in range(16)
        if (table := _size_palette(color))
        for start in range(0, len(table), 64)
    }
    assert len(blocks) == 128


@pytest.mark.medium
@pytest.mark.parametrize("n", [6, 7, 8, 9, 10, 13])
def test_large_size_witness_runs(n: int) -> None:
    table = _large_size_witness(n)
    program = esolangs.generate("Unlambda", table)
    assert len(program.source) <= 12 * (1 << n) + 39 * n - 8
    for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
        stdin = f"{row:0{n}b}"
        assert (
            esolangs.run("Unlambda", program.source, stdin=stdin).unwrap().output
            == table[row]
        )


def _check_pair_tree_cutoff() -> None:
    """Exercise both sides of the n=6 SKI pair-tree switch."""
    from scripts.docs import evidence

    for witness in evidence.construction_boundaries("Unlambda")["pair_tree_cutoff"]:
        n = witness.arity
        table = witness.table()
        source = esolangs.generate("Unlambda", table).source
        for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
            stdin = f"{row:0{n}b}"
            assert (
                esolangs.run("Unlambda", source, stdin=stdin).unwrap().output
                == table[row]
            )
