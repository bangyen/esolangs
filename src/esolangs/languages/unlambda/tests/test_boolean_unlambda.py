"""unlambda generator tests."""

import pytest

import esolangs
from esolangs.generation.helpers import _validate_truth_table
from esolangs.languages.unlambda import generator as boolean
from esolangs.languages.unlambda.generator import _READ, _leaf, unlambda
from scripts.benchmark import WrittenState
from tests.generators.plain_oracles import separated_tree_text
from tests.generators.reader_support import (
    _read_answers,
    assert_emissions_grow_by_a_line,
)
from tests.generators.sample_tables import five_input_sample
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_a_heavy_class,
    assert_halves_in_step,
    assert_three_parts,
    assert_two_halves,
    constant_programs,
    verify_generated,
)


@pytest.mark.medium  # both builds of 456 tables: 0.95s alone
def test_unlambda_binds_repeated_subtrees_and_skips_equal_halves(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Share-taking nodes cut both totals and lengthen no table."""

    _check_constants(range(5, 13))
    # The lists undercut most of these tables; the tree is their rival.
    monkeypatch.setattr(boolean, "_pair_list", lambda *_: "`" * 10**5)
    monkeypatch.setattr(boolean, "_counted_list", lambda *_: "`" * 10**5)
    monkeypatch.setattr(boolean, "machine", lambda _: None)
    assert_analysis_complement("Unlambda", "SubtreeDiagram")
    three = [format(value, "08b") for value in range(256)]
    assert boolean.unlambda("01101001") == (
        "``@`d`k``s``?0i`d`@`d`k``s``?1ii``?0i`d`@`d`k`|``si`kv"
        "``?1i`d`@`d`k``s``?0ii``?1i`d`@`d`k`|``si`kv"
        "`d`@`d`k``s``?0i``s.1e.0"
    )
    for tables, before, after in (
        (three, 38270, 25049),
        (five_input_sample(), 136014, 73117),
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

    n = 11
    table = "".join(str(int(row.bit_count() >= 6)) for row in range(1 << n))
    # The pair list (2,431 chars) ships here; the bound share is its rival's.
    with mock.patch.object(generator, "_pair_list", return_value="`" * 10**5):
        program = unlambda(table)
    assert len(program) == 8619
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
    from esolangs.languages.unlambda.interpreter import _Machine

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


@pytest.mark.medium
def test_parity_attains_the_pair_list_ceiling(monkeypatch) -> None:
    """Parity with row 1 flipped ships the list at T + 35n - 2.

    Interchangeable inputs ship a list by count, and few states a walk, so
    those are withdrawn.
    """
    monkeypatch.setattr(boolean, "machine", lambda _: None)
    monkeypatch.setattr(boolean, "counted_lookup", lambda _: None)
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    for n in range(3, 8):
        table = "".join(str(row.bit_count() & 1 ^ (row == 1)) for row in range(1 << n))
        program = esolangs.generate("Unlambda", table)
        assert len(program.source) == (1 << n) + 35 * n - 2
        assert _evaluate("Unlambda", program, inputs=n) == table


@pytest.mark.medium
def test_the_list_reads_past_ignored_inputs() -> None:
    """Every placement of ignored inputs, four characters each."""
    for n in (2, 3, 4, 5):
        for mask in range(1, 1 << n):
            used = [i for i in range(n) if mask >> i & 1]
            rows = "".join(str(row.bit_count() & 1) for row in range(1 << len(used)))
            table = "".join(
                rows[int("".join(f"{row:0{n}b}"[i] for i in used), 2)]
                for row in range(1 << n)
            )
            program = boolean._pair_list(rows, n, used)
            full = boolean._pair_list(rows, len(used), range(len(used)))
            assert len(program) == len(full) + 4 * (n - len(used))
            assert _evaluate("Unlambda", program, inputs=n) == table


@pytest.mark.medium
def test_the_pair_tree_still_ships_for_three_rows() -> None:
    n = 6
    table = "".join(str(int(row in (12, 20, 21))) for row in range(1 << n))
    program = unlambda(table)
    assert program == boolean._pair_tree(boolean.SubtreeDiagram(table), n)
    assert _evaluate("Unlambda", program, inputs=n) == table


def test_a_weight_can_be_a_large_part_of_the_table() -> None:
    """The numeral once recursed a unit at a time."""
    assert_a_heavy_class("Unlambda")


def test_parts_are_looked_up_one_after_the_other() -> None:
    """One table of six inputs xor another: 4,514 chars as one lookup."""
    assert_two_halves("Unlambda", 1092)
    # Three tables of four inputs xored: 1,156 chars as two lookups.
    assert_three_parts("Unlambda", 646)


def test_one_step_repeats_for_every_input() -> None:
    """Two adjacent ones: 3,043 chars at n=12; past three states ``c`` escapes."""
    adjacent = "".join(str(int("11" in f"{row:012b}")) for row in range(1 << 12))
    assert len(esolangs.generate("Unlambda", adjacent).source) == 158
    for kept in ([0, 1, 2, 3], [1, 2, 4], [0, 3, 5]):
        for divisor in (3, 5):
            rows = "".join(str(int(r % divisor == 0)) for r in range(1 << len(kept)))
            table = "".join(
                rows[int("".join(f"{row:06b}"[i] for i in kept), 2)]
                for row in range(64)
            )
            found = boolean.machine(rows)
            program = boolean._walk(found, 6, kept)
            assert ("`kc" in program) == (len(found.answers) > 3)
            assert _evaluate("Unlambda", program, inputs=6) == table


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Unlambda", 272)
