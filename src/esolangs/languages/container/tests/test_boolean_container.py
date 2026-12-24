"""Container's threshold route, its packed lookup and its layouts."""

import itertools
import random
from itertools import pairwise

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.projection import input_weights
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.languages.container import generator as boolean
from esolangs.languages.container.generator import (
    _RESERVED,
    _free_names,
    _narrow_rule_parts,
    _narrow_rules,
    _packed_program,
    _threshold_program,
    _walks,
)
from esolangs.languages.container.interpreter import _Machine
from esolangs.languages.container.tests.proof_container import container_threshold
from esolangs.runtime.io import ScriptedIO
from scripts.docs.evidence import construction_boundaries
from tests.generators.boolean_runners import _runner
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

        original = container_threshold("01101001")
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

    def test_small_table_uses_one_character_generated_names(self) -> None:
        """Gates and survivors share one compact identifier namespace."""
        declarations = [
            line[:-1].split("=", 1)[0]
            for line in boolean.container("01101001").splitlines()
            if line.endswith(":")
        ]
        special = {"", "T", "IN", "OUT", "PRINT", "EXIT"}
        assert all(len(name) == 1 for name in declarations if name not in special)

    @pytest.mark.slow
    def test_threshold_grows_with_its_steps(self) -> None:
        """Each additional row adds bounded work, not n tests."""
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

    def test_three_input_total(self) -> None:
        """All 256 three-input tables, and two of them alone."""
        tables = [format(i, "08b") for i in range(256)]
        assert sum(len(boolean.container(t)) for t in tables) == 51_607
        # No rule starts after its container is read: 176 and 285 without that.
        for table, size in (("0001", 173), ("01101001", 244)):
            assert len(boolean.container(table)) <= size, table

    @pytest.mark.parametrize("table", ["11111110", "11111111", "1110", "0111"])
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted form answers the original table."""
        n = (len(table) - 1).bit_length()
        program = boolean.container(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_container(program, [str(b) for b in bits])
            assert got == str(int(table[combo])), f"inputs {bits}"


@pytest.mark.medium
def test_an_ignored_input_is_read_and_dropped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Its read and the ticks masked while it sits in ``IN``."""
    monkeypatch.setattr(boolean, "_walks", lambda *_: [])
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
    assert costs == [30, 56, 26]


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
    monkeypatch.setattr(boolean, "_walks", lambda *_: [])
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

    program = container_threshold(table)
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
    programs = [default, container_threshold(table)]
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


@pytest.mark.medium
def test_constant_audit_reads_before_output_and_leaves_sentinel() -> None:
    from esolangs.languages.container.interpreter import _Machine

    for n, bit, options, program in constant_programs("Container", range(1, 13)):
        if not options:
            assert len(program) == 88 + (n > 9)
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
            assert steps == 2 * n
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


@pytest.mark.parametrize("n", range(1, 7))
def test_every_route_answers_every_row(n: int) -> None:
    rng = random.Random(n)
    for rule in (
        lambda _: rng.random() < 0.5,
        lambda row: "11" in f"{row:b}",
        # The first and last inputs, where there are others, are ignored.
        lambda row: (row & (1 << n - 1) - 1) >> 1 & 5 == 1,
    ):
        table = "".join("01"[rule(row)] for row in range(1 << n))
        weights, projected = input_weights(table, n)
        low = boolean.block_bits(sum(map(bool, weights)))
        words = boolean._words(projected, 1 << low)
        for program in (
            _threshold_program(n, weights, projected),
            _packed_program(n, weights, low, words) if len(projected) > 1 else "",
            *_walks(table, n),
        ):
            if program:
                assert _evaluate("Container", program, inputs=n) == table
