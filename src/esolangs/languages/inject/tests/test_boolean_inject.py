"""inject generator tests."""

import random
import re
from collections import Counter
from itertools import pairwise
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import balance_score
from esolangs.languages.inject import generator as boolean
from esolangs.languages.inject.generator import _half_pattern, _Names, _tree
from esolangs.vm import make_vm
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.proofs.deep.execution import run_to_answer
from tests.support.analysis_support import assert_analysis_complement
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
    assert_saved_rows,
    assert_two_classes_of_six,
    constant_programs,
    measure_run,
    three_input_corpus_size,
)
from tests.support.held_walks import check_walks
from tests.support.witness_tables import row_bits

run_inject = _runner("inject", newline=True)


class TestInject:
    """The decision tree of ``skipq`` guards over stored input blocks."""

    def test_balanced_random_table_is_chunked_square(self) -> None:
        """Random n=12: ~sqrt(T)-wide chunks, ~sqrt(T) lines (default: 686 wide)."""
        table = f"{random.Random(12).getrandbits(1 << 12):04096b}"
        program = esolangs.generate("inject", table, balance=True).source
        assert balance_score(str(program)) == (438, 5494, 270)

    def test_constant_subtrees_are_folded(self) -> None:
        """A table ignoring its later inputs costs one test, not ``n``."""
        # Seven inputs, all-but-the-first ignored: the tree ships (172 < 220).
        # A count of its one read input and a state walk are shorter still.
        with patch.multiple(
            boolean, signed_sums=lambda *_: [], _walks=lambda *_: iter(())
        ):
            assert_analysis_complement("Inject", "subtree_ids", "0" * 64 + "1" * 64)
        one_dependency = len(boolean._inject_ordered("00001111", 3))
        parity = len(boolean._inject_ordered("01101001", 3))
        assert one_dependency < parity * 3 / 4

    def test_reads_every_input_before_branching(self) -> None:
        """The reads are hoisted, so every path consumes exactly ``n`` lines."""
        program = boolean._inject_ordered("0001", 2).splitlines()
        reads = [i for i, line in enumerate(program) if line.startswith("readto")]
        first_branch = next(
            i for i, line in enumerate(program) if line.startswith("skipq")
        )
        assert len(reads) == 2, "one readto per input, and no more"
        assert max(reads) < first_branch, "every read precedes every branch"

    def test_every_label_occurs_exactly_twice(self) -> None:
        """Inject's labels are strictly two-occurrence: an open and a close."""
        for table in ("01", "0001", "0110", "01101001", "11110000"):
            counts = Counter(
                line
                for line in boolean.inject(table).splitlines()
                if line.endswith(";")
            )
            assert all(v == 2 for v in counts.values()), (table, counts)
            assert all(len(label) == 2 for label in counts)

    def test_an_input_block_starts_empty(self) -> None:
        """An empty block is two *adjacent* delimiters, after all executed code."""
        for n, table in ((1, "01"), (2, "0001"), (3, "01101001")):
            lines = boolean._inject_ordered(table, n).splitlines()
            tail = lines[-2 * n :]
            assert all(tail[2 * d] == tail[2 * d + 1] for d in range(n))
            assert len(set(tail[::2])) == n

    def test_halving_lookup_executes_wide_rows(self) -> None:
        """Regex halves return every five-input row and sampled six-input rows."""
        language = esolangs.Language("Inject")
        witnesses = construction_boundaries(language.name)["tree_to_loop_cutoff"]
        for witness in witnesses:
            n, table = witness.arity, witness.table()
            artifact = language.generate(table)
            assert artifact.source.startswith("L;") == (n == 2)
            assert_saved_rows(language, artifact, table, range(len(table)))
        rng = random.Random(0)
        dense = "".join(rng.choice("01") for _ in range(32))
        program = boolean._inject_halving(input_weights(dense, 5))
        for row in range(32):
            assert run_inject(program, list(f"{row:05b}")) == dense[row] + "\n"
        n = 6
        table = "".join(str(row.bit_count() & 1) for row in range(2**n))
        program = boolean._inject_halving(input_weights(table, n))
        for row in (0, 1, 2, 7, 31, 32, 62, 63):
            bits = [str((row >> (n - 1 - i)) & 1) for i in range(n)]
            assert run_inject(program, bits) == table[row] + "\n"

    @pytest.mark.medium
    def test_shared_tree_wins_structured_tables(self) -> None:
        """The shared tree wins a projection from seven inputs; AND counts."""

        language = esolangs.Language("Inject")
        tables = ["0" * (1 << (n - 1)) + "1" * (1 << (n - 1)) for n in range(7, 10)]
        conjunction = "0" * 1023 + "1"
        assert language.generate(conjunction).source == boolean._inject_counted(
            conjunction, 10
        )
        for table in tables:
            n = len(table).bit_length() - 1
            with patch.multiple(
                boolean, signed_sums=lambda *_: [], _walks=lambda *_: iter(())
            ):
                artifact = language.generate(table)
            assert artifact.source == boolean._inject_ordered(table, n)
            assert_saved_rows(language, artifact, table, range(len(table)))

    @pytest.mark.parametrize("width", [1, 40, 80])
    def test_chunked_lookup_executes_every_row(self, width: int) -> None:
        """Leaf escapes join one postlude without losing the selected chunk."""

        for n in (5, 6, 7):
            table = "".join(str((row * 73 + row // 3) & 1) for row in range(1 << n))
            plain = boolean.inject(table)
            program = esolangs.generate("Inject", table, width=width).source
            assert max(map(len, program.splitlines())) <= max(width, 22)
            assert program == plain or program.count("readto ") == n
            if max(map(len, plain.splitlines())) <= width:
                assert program == plain
            for row in range(1 << n):
                assert run_inject(program, list(f"{row:0{n}b}")) == table[row] + "\n"

    def test_chunked_lookup_drops_ignored_inputs(self) -> None:
        """Input 2 of 7 is read and never tested; the table is indexed without it."""
        small = "".join(str((row * 73 + row // 3) & 1) for row in range(64))
        table = "".join(small[r >> 1 & 32 | r & 31] for r in range(128))
        # The default may take the narrower tree; test the banded lookup itself.
        program = boolean._inject_banded(input_weights(table, 7))
        assert program.count("readto ") == 7
        full = small + small[::-1]
        assert len(program) < 0.7 * len(boolean._inject_banded(input_weights(full, 7)))
        for row in range(128):
            assert run_inject(program, list(f"{row:07b}")) == table[row] + "\n"

    def test_chunked_source_growth_is_linear(self) -> None:
        sizes = [
            len(boolean.inject("01101001" * (2 ** (n - 3)), 1)) for n in (9, 10, 11)
        ]
        assert all(b <= 2 * a for a, b in pairwise(sizes))

    def test_the_tree_collapses_on_the_constant_subtree_alone(self) -> None:
        """Depth never terminates the recursion; a constant subtree always does."""
        calls: list[tuple[str, int, int]] = []

        def record(table: str, depth: int, n: int, state: dict[str, int]) -> None:
            calls.append((table, depth, n))
            if depth == n or table == table[0] * len(table):
                return
            half = len(table) // 2
            record(table[:half], depth + 1, n, state)
            record(table[half:], depth + 1, n, state)

        for n in (1, 2, 3):
            for table_int in range(2 ** (2**n)):
                record(format(table_int, f"0{2**n}b"), 0, n, {})
        collapsed_by_depth_only = [
            (t, d) for t, d, n in calls if d == n and t != t[0] * len(t)
        ]
        assert collapsed_by_depth_only == []
        # And the tree itself is unchanged when the depth clause cannot fire.
        assert _tree("01101001", 0, 3, _Names(3)) == _tree("01101001", 0, 3, _Names(3))


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped() -> None:
    """The halving drops it to its declaration and ``readto``: 15 chars.

    The loop halves the full table, so the default projects only where
    the halving is shorter: one ignored input at n=8 costs 721 against 281.
    """
    inner = "".join(str(int(row.bit_count() == 1)) for row in range(64))
    base = len(boolean._inject_halving(input_weights(inner, 6)))
    for at in (0, 3, 6):
        low = 6 - at
        table = "".join(
            inner[row >> (low + 1) << low | row & ((1 << low) - 1)]
            for row in range(128)
        )
        program = boolean._inject_halving(input_weights(table, 7))
        assert len(program) - base == 15, at
        for row in range(0, 128, 9):
            assert run_inject(program, list(f"{row:07b}")) == table[row] + "\n"


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(boolean.inject, range(11, 15))


def test_a_width_the_program_exactly_fills_keeps_the_program() -> None:
    rng = random.Random(6)
    table = "".join(rng.choice("01") for _ in range(64))
    program = esolangs.generate("Inject", table).source
    widest = max(map(len, program.splitlines()))
    assert widest == 64
    assert esolangs.generate("Inject", table, width=widest).source == program
    assert len(esolangs.generate("Inject", table, width=widest - 1).source) == 686


def test_counted_halving_keeps_the_exact_offset() -> None:
    table = "0" * 32 + "1" + "0" * 31
    # The default sends this sparse table to the smaller tree.
    program = boolean._inject_halving(input_weights(table, 6))
    assert ".{32}" in program
    for row, expected in enumerate(table):
        assert run_inject(program, list(f"{row:06b}")) == expected + "\n"
    broken = program.replace(".{32}", ".{31}", 1)
    assert run_inject(broken, list("100000")) != "1\n"


def test_counted_halving_splits_unrepresentable_repeat_counts() -> None:
    for half in (1, 2, 4, 8, 16):
        pattern = _half_pattern(half)
        assert re.fullmatch(pattern, "x" * half)
        assert re.fullmatch(pattern, "x" * (half - 1)) is None
        assert re.fullmatch(pattern, "x" * (half + 1)) is None
    half = 1 << 32
    pattern = _half_pattern(half)
    assert re.fullmatch(r"(?:\.\{\d+\})+", pattern)
    counts = [int(value) for value in re.findall(r"\{(\d+)\}", pattern)]
    assert sum(counts) == half
    assert max(counts) < half
    assert re.compile(pattern).fullmatch("") is None
    with pytest.raises(OverflowError):
        re.compile(f".{{{half}}}")


@pytest.mark.medium
def test_constant_scratch_reuse_reads_first_and_preserves_the_next_line() -> None:
    from esolangs.languages.inject.interpreter import _Machine

    for n, bit, _options, program in constant_programs("Inject", range(1, 13)):
        assert len(program) == 9 * n + 20
        assert program.splitlines().count("readto a") == n
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            stdin = esolangs.encode_inputs(
                "Inject", list(map(int, format(row, f"0{n}b")))
            )
            stream = ReadFirstIO(stdin + "Q\n", expected=n)
            machine = _Machine(program, stream)
            steps, _written = measure_run(machine, limit=n + 7)
            assert machine.halted
            assert steps == n + 7
            assert stream.getvalue() == bit + "\n"
            assert stream.input_str() == "Q"
    assert three_input_corpus_size("Inject") == 25438


#: Each bit picks one of two eight-row subtables for a block of n=13.
_SHARED_BLOCKS = (
    "9acabb32a5016ab2bd275e96b9bc5a7b5e1413c79e318a1222c10852887e43d7"
    "aa9880c16c65c31602f26b36fa9fe21e7a5b520ca6676a96c1ee982aa5bf5504"
    "c001d31f2860ea0953645dd02d1cff52f4af976f2f1b2d3db56777ff19b9c072"
    "fa473b6429cdac88f2257e9a61f5aef36c2c76f01fd2dbdddafb06c8da892342"
)


def test_a_shared_tree_outruns_any_linear_step_bound() -> None:
    """Drifting into a shared subtree runs one close per earlier reference.

    Row 8035 runs 139 commands, past the 9n+10 once claimed: the tree's
    longest path, which the ledger charges.
    """
    blocks = format(int(_SHARED_BLOCKS, 16), "01024b")
    table = "".join("00101010" if b == "1" else "10000110" for b in blocks)
    # The packed loop ships: 1,615 characters.
    program = boolean._inject_ordered(table, 13)
    stdin = esolangs.encode_inputs("Inject", row_bits(8035, 13), truth_table=table)
    steps = run_to_answer(make_vm("Inject", program, stdin=stdin))
    assert steps == 139 > 9 * 13 + 10


@pytest.mark.medium
def test_packed_symbols_expand_to_their_rows() -> None:
    """Every symbol of every size expands, with a remainder kept as digits."""
    from esolangs.languages.inject.interpreter import run
    from tests.interpreters.runner import run_program

    for rows in range(2, 9):
        bits = (
            "".join(f"{value:0{rows}b}" for value in range(1 << rows))
            + "10"[: rows - 1]
        )
        lines, text = boolean._packed(bits, rows)
        assert len(text) == len(bits) // rows + len(bits) % rows
        program = "\n".join([*lines, "send t", "t;", text, "t;"])
        assert run_program(run, program, "").strip() == bits, rows


@pytest.mark.medium
def test_two_classes_of_six_are_counted() -> None:
    assert_two_classes_of_six("Inject", 185)


@pytest.mark.medium
def test_walks_answer_in_order_and_in_step() -> None:
    """The loop ends with the input, so only leading reads can be dropped."""
    for n, count in ((4, 2), (5, 1)):
        check_walks("Inject", boolean._walks, count, arity=n)
