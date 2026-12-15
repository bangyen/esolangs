"""brainif generator tests."""

import random
from functools import partial
from itertools import pairwise
from unittest.mock import patch

import pytest

import esolangs
from esolangs import run as execute
from esolangs.languages.brainif import generator as boolean
from esolangs.languages.brainif._linear import _Strip
from esolangs.languages.brainif.generator import _brainif_tree
from esolangs.languages.brainif.tests.resource_witnesses import (
    larger_size_witness,
    size_witness,
)
from esolangs.runtime.io import ScriptedIO
from scripts.benchmark import WrittenState
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.proofs.test_scaling_formulas import (
    check_exhaustive_four_input_size,
    check_size_bound,
)
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO, count_steps
from tests.support.generator_support import (
    assert_parity_at_most_doubles,
    assert_saved_rows,
    evaluate_generated,
)
from tests.support.witness_tables import witnesses

run_brainif = _runner("brainif", lines=True)


class TestBrainIf:
    """The DAG selector and the retained width-constrained tree/spatial route."""

    def test_the_answer_byte_is_built_once(self) -> None:
        """The climb to 48 is paid before the tree, not once per digit."""
        for table in ("10", "0110", "11111110", "01101001"):
            assert boolean.brainif(table, width=1000).count("increment") == 49
        assert all(
            f"if {value} increment" in boolean.brainif("00000000", width=1000)
            for value in range(48)
        )

    def test_one_shared_output_tail(self) -> None:
        """Both answers print from the same two lines."""
        _check_or_zero_entries()
        program = boolean.brainif("0110")
        assert program.count("output") == 2

    def test_constant_subtrees_fold(self) -> None:
        """A constant slice stops the branching, though not the reads."""
        assert len(boolean.brainif("11111111", width=1000)) < len(
            boolean.brainif("11110000", width=1000)
        )
        assert len(boolean.brainif("11110000", width=1000)) < len(
            boolean.brainif("10010110", width=1000)
        )

        from esolangs.generation.decision import fold_subtables

        assert boolean.fold_subtables is fold_subtables
        with patch.object(
            boolean,
            "fold_subtables",
            side_effect=lambda table, terminals, branch: fold_subtables(
                table.translate(str.maketrans("01", "10")), terminals, branch
            ),
        ) as corrupted:
            assert evaluate_generated("BrainIf", "0001", width=1000) == "1110"
            assert corrupted.called

    @staticmethod
    def _tests(program: str) -> int:
        """Count branch tests: an ``if 49 goto`` straight after a read."""
        lines = program.splitlines()
        return sum(
            a == "if 0 input" and b.startswith("if 49 goto") for a, b in pairwise(lines)
        )

    @staticmethod
    def _reads(program: str, stdin: str) -> tuple[str, int]:
        """Run ``program`` and return its answer and how many inputs it read."""
        from esolangs.languages.brainif.interpreter import run

        io = ScriptedIO(stdin)
        run(program.splitlines(), io)
        return io.getvalue(), io.reads

    def test_constants_test_nothing(self) -> None:
        """The positive control: a constant reads its inputs and prints."""
        for table in ("0" * 8, "1" * 8, "0" * 32):
            program = boolean.brainif(table, width=1000)
            n = len(table).bit_length() - 1
            assert self._tests(program) == 0
            assert program.count("input") == n
            for row in range(2**n):
                bits = [str((row >> (n - 1 - i)) & 1) for i in range(n)]
                assert run_brainif(program, bits) == table[0]
        assert len(boolean.brainif("0" * 8, width=1000)) == 854
        assert (
            len(boolean.brainif("0" * 32, width=1000)) < 1200
        )  # a 2,864-character lookup before

    def test_only_dependent_levels_are_tested(self) -> None:
        """A level whose halves agree is read and stepped past, never tested."""
        assert (
            self._tests(boolean.brainif("00001111", width=1000)) == 1
        )  # the first input
        assert (
            self._tests(boolean.brainif("01010101", width=1000)) == 1
        )  # the last input
        assert (
            self._tests(boolean.brainif("00110011", width=1000)) == 1
        )  # the middle one
        assert (
            self._tests(boolean.brainif("00010011", width=1000)) == 4
        )  # the full tree has 7
        for table in ("00110011", "00010011", "01011010"):
            program = boolean.brainif(table, width=1000)
            for row in range(8):
                bits = "".join(f"{(row >> (2 - i)) & 1}" for i in range(3))
                assert self._reads(program, bits) == (table[row], 3)

    def test_equal_spans_share_their_code(self) -> None:
        """Parity has two distinct spans per level, so two tests a level."""
        assert self._tests(boolean.brainif("01101001", width=1000)) == 5
        assert self._tests(boolean.brainif("0110100110010110", width=1000)) == 7

    def test_wide_tables_on_few_inputs_stay_a_tree(self) -> None:
        """Ignored inputs no longer push a table onto the linear lookup."""
        table = "0110" * 16  # six inputs, depending on the last two
        program = boolean.brainif(table, width=1000)
        assert self._tests(program) == 3
        assert len(program) < len(boolean.brainif("0110", width=1000)) + 400
        for row in (0, 1, 2, 3, 21, 42, 63):
            bits = "".join(f"{(row >> (5 - i)) & 1}" for i in range(6))
            assert self._reads(program, bits) == (table[row], 6)

    def test_pruning_never_grows_a_table(self) -> None:
        """No table through four inputs is longer than its unpruned tree."""
        for n in (1, 2, 3, 4):
            for i in range(0, 1 << (1 << n), 1 if n < 4 else 257):
                table = format(i, f"0{1 << n}b")
                unpruned = _brainif_tree(table, prune=False)
                assert len(_brainif_tree(table)) <= len(unpruned)
        tables = [format(i, "08b") for i in range(256)]
        assert sum(len(boolean.brainif(t)) for t in tables) == 269_986
        assert sum(len(_brainif_tree(t, prune=False)) for t in tables) == 336_716

    def test_spatial_lookup_executes_wide_rows(self) -> None:
        """Fresh scratch cells route sampled six-input rows."""
        n = 6
        table = "".join(str(row.bit_count() & 1) for row in range(2**n))
        program = boolean.brainif(table, width=1000)
        for row in (0, 1, 2, 7, 31, 32, 62, 63):
            bits = [str((row >> (n - 1 - i)) & 1) for i in range(n)]
            assert run_brainif(program, bits) == table[row]


# 1, 11 and 12 build the same programs, as do 40 and 80.
@pytest.mark.parametrize("width", [1, 13, 40])
def test_brainif_zero_landing_executes_all_small_tables(width: int) -> None:
    from esolangs.languages.brainif.interpreter import run

    for n in range(1, 4):
        for table in witnesses(n):
            program = boolean.brainif(table, width)
            for row, expected in enumerate(table):
                bits = list(format(row, f"0{n}b"))
                io = ScriptedIO("".join(bits) + "sentinel")
                run(program.splitlines(), io)
                assert io.getvalue() == expected
                assert io.input_str() == "sentinel"


def test_brainif_zero_landing_output_floor_and_corpus_size() -> None:
    language = esolangs.Language("brainif")
    witnesses = construction_boundaries(language.name)["zero_jump_fallback_cutoff"]
    for witness in witnesses:
        table = witness.table()
        with patch.object(
            boolean, "_brainif_zero_jumps", wraps=boolean._brainif_zero_jumps
        ) as route:
            artifact = language.generate(table, width=1)
        assert route.call_count == int(witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))

    program = boolean.brainif("0110", 1)
    assert max(map(len, program.splitlines())) == 16
    assert len(program) == 1198
    assert (
        sum(len(boolean.brainif(format(value, "08b"), 1)) for value in range(256))
        == 309_097
    )
    for row, expected in enumerate("0110"):
        assert run_brainif(program, list(format(row, "02b"))) == expected


@pytest.mark.parametrize("width", [1, 80])
def test_brainif_zero_landing_public_and_larger_samples(width: int) -> None:

    for n in range(2, 7):
        table = "".join(str((row * 73 + row // 3) % 2) for row in range(2**n))
        program = esolangs.generate("BrainIf", table, width=width).source
        for row in [0, 1, 2**n // 3, 2**n - 1]:
            stdin = format(row, f"0{n}b")
            assert (
                execute("BrainIf", program, stdin=stdin).unwrap().output == table[row]
            )
            assert (
                execute("BrainIf", str(program), stdin=stdin).unwrap().output
                == table[row]
            )


def test_brainif_unpruned_large_tree_uses_spatial_fallback() -> None:
    language = esolangs.Language("BrainIf")
    witnesses = construction_boundaries("BrainIf")["tree_to_width_lookup"]
    for witness in witnesses:
        n, table = witness.arity, witness.table()
        with patch.object(
            boolean, "_brainif_linear", wraps=boolean._brainif_linear
        ) as lookup:
            artifact = language.generate(table, width=80)
        assert lookup.call_count == int(n == 5)
        restored = language.from_json(language.to_json(artifact))
        prepared = language.prepare(restored)
        for row in (0, 1, len(table) // 2, len(table) - 1):
            result = prepared.evaluate([int(bit) for bit in f"{row:0{n}b}"])
            assert result.answer == table[row]
            assert result.observation.input_reads == n

    table = "".join(str(row.bit_count() % 2) for row in range(32))
    program = _brainif_tree(table, prune=False)
    for row in [0, 1, 7, 13, 31]:
        assert run_brainif(program, list(format(row, "05b"))) == table[row]


def test_linear_lookup_drops_ignored_inputs() -> None:
    """A 6-input table ignoring its last input: smaller, and every row executes."""
    from esolangs import generate

    small = "".join(str((row * 73 + row // 3) % 2) for row in range(32))
    table = "".join(bit * 2 for bit in small)
    program = generate("BrainIf", table, width=1).source
    assert len(program) < 0.8 * len(
        generate("BrainIf", small + small[::-1], width=1).source
    )
    for row in range(64):
        assert run_brainif(program, list(format(row, "06b"))) == table[row]


@pytest.mark.medium
def test_linear_lookup_loops_stop_at_a_shared_marker_cell() -> None:
    """Ignored inputs 1-7 put levels 0 and 8 on one marker cell: only level 0 loops."""
    from esolangs import generate
    from esolangs.generation.projection import input_weights
    from esolangs.languages.brainif.interpreter import run

    n, kept = 12, [0, 8, 9, 10, 11]
    small = "01101001100101101001011001101001"
    table = "".join(
        small[sum((r >> (n - 1 - i) & 1) << (4 - k) for k, i in enumerate(kept))]
        for r in range(1 << n)
    )
    weights = [16 if i == 0 else 1 << (11 - i) if i in kept else 0 for i in range(n)]
    assert input_weights(table, n) == (tuple(weights), small)
    assert _Strip(small + "0" * n, weights).levels == [0]
    # Contiguous inputs keep both loops; the ignored-input gap causes the collision.
    assert _Strip(small + "0" * 5, [16, 8, 4, 2, 1]).levels == [0, 1]
    program = generate("BrainIf", table, width=1).source
    for essential in range(32):
        for ignored in "01":
            bits = [ignored] * n
            for i, bit in zip(kept, f"{essential:05b}", strict=True):
                bits[i] = bit
            stdin = "".join(bits)
            io = ScriptedIO(stdin + "Q")
            run(program.splitlines(), io)
            assert io.getvalue() == table[int(stdin, 2)]
            assert io.reads == n
            assert io.input_char() == ord("Q")


@pytest.mark.medium
def test_parity_source_at_most_doubles_per_input() -> None:
    assert_parity_at_most_doubles(partial(boolean.brainif, width=1000), range(8, 12))


def test_loop_depth_rule_is_within_the_bar_of_the_measured_best(monkeypatch) -> None:
    """``_top_level`` is the sweep's argmin, or under 4% from it at odd n < 10.

    Checked at the arities where the rule and the old cap of 4 differ or
    agree on a seeded random table: n=5..10 (rule 1, 1, 2, 2, 3, 3).
    """
    from esolangs.languages.brainif import _linear
    from esolangs.languages.brainif._linear import _top_level

    rng = random.Random(11)
    for n in (5, 6, 7, 8, 9, 10):
        table = "".join(rng.choice("01") for _ in range(1 << n))
        sizes = []
        for top in range(5):
            monkeypatch.setattr(
                _linear, "_top_level", lambda m, top=top: min(top, (m - 2) // 2)
            )
            sizes.append(len(_brainif_tree(table)))
        monkeypatch.undo()
        assert sizes[_top_level(n)] <= 1.04 * min(sizes), (n, sizes)


def test_a_narrow_five_input_lookup_has_an_exact_size() -> None:
    """The single-one table's strip walks every unlooped level's guards in full."""
    table = "0" * 31 + "1"
    program = esolangs.generate("brainif", table, width=1).source
    assert len(str(program)) == 3997
    assert _evaluate("BrainIf", program, inputs=5) == table


@pytest.mark.parametrize("n", [1, 3, 4, 5, 6, 8, 12])
def test_constants_read_first_and_leave_the_next_record(n) -> None:
    from esolangs.languages.brainif.interpreter import run

    for bit in "01":
        for options in ({}, {"width": 1}, {"balance": True}):
            program = esolangs.generate("BrainIf", bit * (1 << n), **options).source
            if not options:
                assert len(program) == 28 * n + (770 if bit == "0" else 11)
            rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
            for row in rows:
                io = ReadFirstIO(format(row, f"0{n}b") + "Q", expected=n)
                run(program.splitlines(), io)
                assert io.getvalue() == bit
                assert io.reads == n
                assert io.input_char() == ord("Q")


def _check_or_zero_entries() -> None:
    from checks.certification.resource_evidence import resource_bounds
    from esolangs.languages.brainif.interpreter import _Machine

    workspace = resource_bounds("BrainIf")["workspace"].formula
    for n, mask in ((1, 1), (3, 4), (6, 33), (8, 255), (8, 192)):
        table = "".join(str(int(bool(row & mask))) for row in range(1 << n))
        program = boolean.brainif(table)
        for row in (0, 1, (1 << n) // 3, (1 << n) - 1):
            io = ReadFirstIO(f"{row:0{n}b}Q", expected=n)
            machine = _Machine(program.split("\n"), io)
            written = WrittenState(machine.workspace_snapshot())
            count_steps(machine, 4 * n + 50, written=written)
            assert io.getvalue() == table[row]
            assert io.past_end == 0
            assert io.input_char() == ord("Q")
            assert written.bits <= workspace(n, program)


@pytest.mark.parametrize("width", [None, 1, 80])
def test_emitted_spelling_and_targets_match_the_spec(width: int | None) -> None:
    for table in ("00", "11", "0001", "0" * 31 + "1"):
        lines = boolean.brainif(table, width).splitlines()
        for line in lines:
            _, _, command = line.split(maxsplit=2)
            if command.startswith("goto "):
                assert 1 <= int(command.split()[1]) <= len(lines)
            else:
                assert command in {
                    "increment",
                    "move left",
                    "move right",
                    "input",
                    "output",
                }
        assert_runner_rows(run_brainif, "\n".join(lines), table)


@pytest.mark.medium
def test_exhaustive_four_input_size() -> None:
    check_exhaustive_four_input_size("BrainIf")


# Local seconds: n=13 0.78, 14 1.67, 15 3.23, 16 7.1, 17 14.7; n=17 in the
# fast band crossed its 30 s hard stop on CI and killed the worker (run
# 46682569059).
@pytest.mark.medium
@pytest.mark.parametrize(
    "n",
    [
        *range(5, 12),
        *(pytest.param(n, marks=pytest.mark.medium) for n in (12, 13, 14, 15)),
        *(pytest.param(n, marks=pytest.mark.slow) for n in (16, 17)),
    ],
)
def test_larger_size_witness_runs(n: int) -> None:
    table = size_witness(n)
    if n >= 8:
        from esolangs.languages.brainif.tests.formulas import scaling_terms

        assert (
            len(boolean._brainif_dag(larger_size_witness(n)))
            == scaling_terms(n, "")["S"]
        )
    program = esolangs.generate("BrainIf", table)
    assert check_size_bound("BrainIf", n, table, program)
    assert _evaluate("BrainIf", program, inputs=n, max_rows=1 << n) == table
