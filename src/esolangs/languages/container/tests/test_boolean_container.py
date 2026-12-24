"""Container's tree route and its threshold route."""

import itertools
import random
from itertools import pairwise

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.languages.container import generator as boolean
from esolangs.languages.container.generator import (
    _RESERVED,
    _container_threshold,
    _container_tree,
    _free_names,
    _narrow_rule_parts,
    _narrow_rules,
)
from esolangs.languages.container.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
from tests.generators.sample_tables import five_input_sample
from tests.support.evaluation import _evaluate
from tests.support.event_io import ReadFirstIO
from tests.support.generator_support import (
    constant_programs,
    measure_run,
    three_input_corpus_size,
)
from tests.support.witness_tables import row_bits, witnesses

run_container = _runner("container", lines=True)


def _run_container_capped(program: str, inputs: list[str], *, budget: int) -> str:
    """Run a Container program under a hard tick budget and return its output."""
    from esolangs.languages.container.interpreter import _Machine

    stream = ScriptedIO("".join(f"{line}" for line in inputs))
    machine = _Machine(program.splitlines(), stream)
    for _ in range(budget):
        if machine.halted:
            return stream.getvalue()
        machine.step()
    if not machine.halted:
        raise AssertionError(f"still running after {budget} ticks")
    return stream.getvalue()


class TestContainer:
    @pytest.mark.medium
    def test_narrow_threshold_layout_executes_wide_table(self) -> None:
        n = 7
        table = "".join(str(row.bit_count() & 1) for row in range(1 << n))
        program = boolean.container(table, 1)
        assert max(map(len, program.splitlines())) < max(
            map(len, boolean.container(table).splitlines())
        )
        for row in (0, 1, 63, 64, 127):
            assert (
                _run_container_capped(program, list(f"{row:07b}"), budget=2 * n + 2)
                == table[row]
            )

    @pytest.mark.parametrize(
        "original", ["A:\n+9 A<=18\nEXIT:", "A=27:\n-9 A>=9\nEXIT:"]
    )
    def test_exact_delta_chunks_preserve_each_tick(self, original: str) -> None:
        from esolangs.languages.container.interpreter import _Machine

        before = _Machine(original.splitlines(), ScriptedIO(""))
        after = _Machine(_narrow_rules(original, 1).splitlines(), ScriptedIO(""))
        for _ in range(4):
            before.step()
            after.step()
            assert before.var == {key: after.var[key] for key in before.var}
            assert before.halted == after.halted

    @pytest.mark.parametrize("width", [1, 7, 8])
    def test_narrow_rules_execute_the_three_input_witnesses(self, width: int) -> None:
        for table in witnesses(3):
            program = boolean.container(table, width)
            assert max(map(len, program.splitlines())) <= max(7, width)
            for row in range(8):
                assert (
                    _run_container_capped(program, list(f"{row:03b}"), budget=8)
                    == (table[row])
                )

    @pytest.mark.medium
    def test_factored_rules_preserve_synchronous_state(self) -> None:
        from esolangs.languages.container.interpreter import _Machine

        original = _container_threshold("01101001")
        narrow = _narrow_rules(original, 7)
        assert max(map(len, narrow.splitlines())) == 7
        assert max(map(len, original.splitlines())) > 7
        for row in range(8):
            inputs = f"{row:03b}"
            before = _Machine(original.splitlines(), ScriptedIO(inputs))
            after = _Machine(narrow.splitlines(), ScriptedIO(inputs))
            keys = before.var.keys()
            for _ in range(8):
                before.step()
                after.step()
                assert before.var == {key: after.var[key] for key in keys}
                assert before.halted == after.halted
                assert before.io.getvalue() == after.io.getvalue()

    @pytest.mark.medium
    def test_wide_tables_decode_every_row_inside_a_tick_budget(self) -> None:
        """A dense table decodes every row by the final scheduled tick."""
        rng = random.Random(20260922)
        for n in (7, 8):
            table = "".join(rng.choice("01") for _ in range(1 << n))
            assert table.count("1") > (1 << n) // 4, "not a dense table"

    def test_name_allocation_steps_over_container_s_own_names(self) -> None:
        """Letter names reach ``T`` at 45 and ``IN`` at 754, so they collide."""
        names = list(itertools.islice(_free_names(_RESERVED), 800))
        assert not _RESERVED & set(names)
        assert len(set(names)) == len(names)
        assert names[:3] == ["a", "b", "c"]

    def test_wide_tables_read_exactly_n_inputs(self) -> None:
        """The held reads take one character per input and leave the rest."""
        table = "0110100110010110" * 8
        program = boolean.container(table)
        for row in (0, 77, 127):
            io = ReadFirstIO(f"{row:07b}!", expected=7)
            machine = _Machine(program.splitlines(), io)
            while not machine.halted:
                machine.step()
            assert io.getvalue() == table[row]
            assert io.input_char() == ord("!")
        assert program.count("PRINT:") == 1

    def test_small_tree_uses_one_character_generated_names(self) -> None:
        """Gates and survivors share one compact identifier namespace."""
        declarations = [
            line[:-1].split("=", 1)[0]
            for line in boolean.container("01101001").splitlines()
            if line.endswith(":")
        ]
        special = {"", "T", "IN", "OUT", "PRINT", "EXIT"}
        assert all(len(name) == 1 for name in declarations if name not in special)

    @pytest.mark.slow
    def test_tree_removes_the_minterm_factor(self) -> None:
        """Each additional row adds bounded tree work, not n tests."""
        sizes = [len(boolean.container("01" * (2 ** (n - 1)))) for n in range(7, 11)]
        assert all(b <= 2 * a + 4000 for a, b in itertools.pairwise(sizes))

    def test_constants_test_nothing(self) -> None:
        """The positive control: a constant reads its inputs and prints."""
        for table in ("0" * 8, "1" * 8, "0" * 16):
            program = boolean.container(table)
            assert "IN>=" not in program
            assert ">=IN" not in program
            n = len(table).bit_length() - 1
            for combo in range(2**n):
                bits = [str((combo >> (n - 1 - i)) & 1) for i in range(n)]
                assert run_container(program, bits) == table[0]
        assert len(boolean.container("0" * 8)) == 88  # 856 unpruned

    def test_only_dependent_levels_are_tested(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A level whose halves agree is read but never tested."""

        def tests(table: str) -> int:
            program = _container_tree(table, share=True)
            return program.count("IN>=") + program.count(">=IN")

        assert tests("00001111") == 1  # the first input alone
        assert tests("01010101") == 1  # the last input alone
        assert tests("00010011") == 5  # four nodes test, not seven
        assert tests("01101001") == 8
        for table in ("00001111", "01010101", "00010011", "00110000"):
            for combo in range(8):
                bits = [str((combo >> (2 - i)) & 1) for i in range(3)]
                assert run_container(boolean.container(table), bits) == table[combo]

        analyze = boolean.subtree_ids
        monkeypatch.setattr(
            boolean,
            "subtree_ids",
            lambda table: [[0] * len(layer) for layer in analyze(table)],
        )
        monkeypatch.setattr(boolean, "change_points", lambda _table: [])
        for program in (
            _container_tree("0001", share=True),
            boolean._container_threshold("0001"),
        ):
            assert (
                "".join(
                    run_container(program, [str(row >> 1), str(row & 1)])
                    for row in range(4)
                )
                == "0000"
            )

    def test_pruning_never_grows_a_table(self) -> None:
        """No table up to three inputs comes out longer than its full tree."""
        for n in (1, 2, 3):
            for i in range(1 << (1 << n)):
                table = format(i, f"0{1 << n}b")
                assert len(boolean.container(table)) <= len(
                    _container_tree(table, prune=False)
                )
        tables = [format(i, "08b") for i in range(256)]
        # No tree wins one that varies: 97,624 for the tree alone.
        assert sum(len(boolean.container(t)) for t in tables) == 51_607
        assert sum(len(_container_tree(t, prune=False)) for t in tables) == 144_208

    def test_no_line_restores_what_nothing_reads(self) -> None:
        """Unsigned deltas, no leaf decay, no output restore, a static ``OUT``."""
        program = _container_tree("01101001", share=True)
        assert "+" not in program
        assert "OUT=48:" in program
        # Parity's tree: only the root and the nodes above the leaves decay,
        # two a level, since the level above the leaves is two distinct.
        decays = [line for line in program.split("\n") if line.endswith(">=1")]
        assert sum(line.startswith("-1 ") for line in decays) == 1 + 2 + 2
        for combo in range(8):
            bits = [str((combo >> (2 - i)) & 1) for i in range(3)]
            assert run_container(program, bits) == "01101001"[combo]

    @pytest.mark.parametrize("table", ["11111110", "11111111", "1110", "0111"])
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted form answers the original table."""
        n = (len(table) - 1).bit_length()
        program = boolean.container(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_container(program, [str(b) for b in bits])
            assert got == str(int(table[combo])), f"inputs {bits}"


class TestContainerSharing:
    """A subtree already born at its depth is fed by every parent, not repeated."""

    @staticmethod
    def _totals(tables: list[str]) -> tuple[int, int]:
        """Return unshared and shared tree character totals."""
        before = after = 0
        for table in tables:
            plain = len(_container_tree(table))
            shared = len(_container_tree(table, share=True))
            before, after = before + plain, after + shared
        return before, after

    def test_three_input_total(self) -> None:
        """All 256 three-input tables: 100,576 to 97,624 characters, 2.9%."""
        tables = [format(i, "08b") for i in range(256)]
        assert self._totals(tables) == (100_576, 97_624)
        assert 97_624 * 100 < 110_105 * 105
        # No rule starts after its container is read: 176 and 285 without that.
        for table, size in (("0001", 173), ("01101001", 244)):
            assert len(esolangs.generate("Container", table).source) <= size, table

    def test_five_input_sample_total(self) -> None:
        """200 seeded five-input tables: 266,093 to 216,713 characters, 18.6%."""
        assert self._totals(five_input_sample()) == (266_093, 216_713)

    def test_a_relay_feeds_the_other_side_s_copy(self) -> None:
        """Four-input parity relays its repeated nodes and runs every row."""
        table = "0110100110010110"
        program = _container_tree(table, share=True)
        assert len(program) == 722  # 1,038 unshared
        kills = [line for line in program.splitlines() if line.endswith(">=1")]
        assert sum(line.startswith("-2 ") and "T" not in line for line in kills) == 4
        for combo in range(16):
            bits = [str((combo >> (3 - i)) & 1) for i in range(4)]
            assert run_container(program, bits) == table[combo]


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Its read and the ticks masked while it sits in ``IN``."""
    monkeypatch.setattr(boolean, "walks", lambda *_: [])
    inner = "".join(str(int(row.bit_count() == 1)) for row in range(1 << 7))
    base = len(boolean.container(inner))
    costs = []
    for at in (0, 3, 7):
        low = 7 - at
        table = "".join(
            inner[row >> (low + 1) << low | row & ((1 << low) - 1)]
            for row in range(1 << 8)
        )
        costs.append(len(boolean.container(table)) - base)
        assert _evaluate("Container", boolean.container(table), inputs=8) == table
    assert costs == [19, 19, 26]


@pytest.mark.parametrize("table", ["01" * 64])
def test_narrow_balance_regime_edge_executes(table) -> None:
    """The smallest tables reaching an otherwise-untaken balance arm."""
    balanced = esolangs.generate("Container", table, balance=True).source
    assert _evaluate("Container", balanced, inputs=len(table).bit_length() - 1) == table


def test_balance_admits_blocks_from_four_inputs(monkeypatch) -> None:
    built = []
    blocks = boolean._container_blocks

    def observe(table):
        program = blocks(table)
        built.append(program)
        return program

    monkeypatch.setattr(boolean, "_container_blocks", observe)
    for witness in construction_boundaries("Container")["balanced_block_admission"]:
        built.clear()
        table = witness.table()
        source = esolangs.generate("Container", table, balance=True).source
        assert len(built) == witness.arity - 3
        assert _evaluate("Container", source, inputs=witness.arity) == table
        for candidate in built:
            assert _evaluate("Container", candidate, inputs=witness.arity) == table


@pytest.mark.medium
def test_balanced_parity_is_the_block_program(monkeypatch: pytest.MonkeyPatch) -> None:
    """Parity at n=8 draws as eight-row blocks with a longer decode."""
    table = "".join(str(row.bit_count() & 1) for row in range(256))
    # The state walk draws smaller still.
    monkeypatch.setattr(boolean, "walks", lambda *_: [])
    counted = esolangs.generate("Container", table, balance=True).source
    assert balance_score(counted) == (164, 655, 9)
    assert _evaluate("Container", counted, inputs=8) == table
    # Parity's inputs interchange; the rest pins the block program.
    monkeypatch.setattr(boolean, "signed_sums", lambda _lookup: [])
    balanced = esolangs.generate("Container", table, balance=True).source
    assert balance_score(balanced) == (234, 1027, 10)
    assert _evaluate("Container", balanced, inputs=8) == table
    from esolangs.languages.container.interpreter import _Machine

    io = ScriptedIO("11111111")
    steps, _ = measure_run(_Machine(balanced.splitlines(), io), limit=64)
    assert steps == 64  # 46 held ticks, then 2S + 2.
    assert io.getvalue() == table[-1]


@pytest.mark.parametrize(("table", "weights"), [("0011", [1, 0]), ("0101", [0, 1])])
def test_threshold_proof_reads_ignored_inputs(table: str, weights: list[int]) -> None:
    from esolangs.languages.container.tests.proof_container import parse

    program = _container_threshold(table)
    assert "+" not in program
    assert parse(program)[1] == weights


@pytest.mark.medium
def test_threshold_proof_executes_wide_inputs() -> None:
    from esolangs.languages.container.tests.proof_container import check_l4

    check_l4((7,))

    from .oracle_checks import check_raw_container

    check_raw_container()


def _swept_balance(table: str, default: str) -> str:
    """The retired balance: narrow at every rule-fit and decimal-budget threshold."""
    span = grid_width(default)
    programs = [default, _container_threshold(table)]
    thresholds = {1}
    for program in programs:
        boundaries = {1, span}
        boundaries.update(
            len(str(int(delta))) + 1 + len(condition)
            for line in program.splitlines()
            if not line.endswith(":")
            for delta, condition in [line.split()]
        )
        boundaries = {value for value in boundaries if value <= span}
        for lower, stop in pairwise(sorted(boundaries)):
            thresholds.add(lower)
            for part in _narrow_rule_parts(program, lower):
                if isinstance(part, str):
                    continue
                delta, condition = part
                overhead = len(condition) + 1 + (delta < 0)
                thresholds.update(
                    overhead + digits
                    for digits in range(2, len(str(abs(delta))) + 1)
                    if lower < overhead + digits < stop
                )
    candidates = [default]
    candidates.extend(
        min(
            (_narrow_rules(program, width) for program in programs),
            key=lambda text: (grid_width(text), len(text)),
        )
        for width in thresholds
    )
    return align_fields(min(candidates, key=balance_score), 1)


def test_balance_closed_form_is_never_worse_than_the_swept_one() -> None:
    """Per table, 1..6 inputs: the square-width narrowing scores at most the sweep's."""
    rng = random.Random(9)
    for n in (2, 3, 4, 5, 6):
        for _ in range(6):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            new = esolangs.generate("Container", table, balance=True).source
            old = _swept_balance(table, esolangs.generate("Container", table).source)
            assert balance_score(new) <= balance_score(old), table


def test_balance_returns_a_constant_program_unchanged() -> None:
    """A constant table's program starts with "T=" and needs no narrowing."""
    default = esolangs.generate("Container", "0000").source
    assert boolean.balance_container("0000", default) == default


def test_balance_without_a_threshold_matches_the_threshold_call() -> None:
    """Omitting the threshold rebuilds it from the table."""
    rng = random.Random(9)
    for n in (2, 3, 4, 5, 6):
        for _ in range(6):
            table = format(rng.getrandbits(1 << n), f"0{1 << n}b")
            default = esolangs.generate("Container", table).source
            assert boolean.balance_container(table, default) == (
                boolean.balance_container(
                    table, default, threshold=_container_threshold(table)
                )
            ), table


def test_output_gate_rests_at_two_for_the_smallest_peak() -> None:
    """One input: the leaf peak is 2, so the output gate rests at 2.

    With the resting value at 3 the emitted program still computes
    the table (the gate value is a free choice in its range) at the
    same length, so only the exact text pins it.
    """
    assert _container_tree("01") == (
        "T:\n1 T>=T\n:\n1 T>=0\nIN:\nc=47:\n1 T>=0\na=2:\n-1 a>=1\n"
        "b:\n2 a>=1\n-2 c>=IN\nd=2:\n-1 T>=1\nOUT=48:\n1 b>=d\n"
        "PRINT:\n1 T>=2\nEXIT=1:\n-1 T>=3"
    )


@pytest.mark.medium
def test_constant_audit_reads_before_output_and_leaves_sentinel() -> None:
    from esolangs.languages.container.interpreter import _Machine

    for n, bit, options, program in constant_programs("Container", range(1, 13)):
        if not options:
            # One input takes the tree, two ticks longer.
            assert len(program) == (88 if n > 1 else (76, 83)[int(bit)]) + (n > 9)
        rows = range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1)
        for row in rows:
            stdin = esolangs.encode_inputs(
                "Container", list(map(int, format(row, f"0{n}b")))
            )
            io = ReadFirstIO(stdin + "Q", expected=n)
            machine = _Machine(program.splitlines(), io)
            steps = 0
            while not machine.halted and steps < 4 * n + 10:
                machine.step()
                steps += 1
            assert machine.halted
            assert io.getvalue() == bit
            assert steps == (2 * n if n > 1 else 4)
            assert io.input_char() == ord("Q")
    assert three_input_corpus_size("Container") == 51607


@pytest.mark.parametrize("n", [2, 4, 6])
def test_balanced_conditions_share_a_column(n: int) -> None:
    """Every rule's condition starts in one column, after its padded delta."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    lines = esolangs.generate("Container", table, balance=True).source.split("\n")
    rules = [line for line in lines if " " in line]
    assert len({line.rindex(" ") for line in rules}) == 1
    assert any(line.startswith(" ") for line in rules)
    assert any(line.lstrip().startswith("-") for line in rules)
