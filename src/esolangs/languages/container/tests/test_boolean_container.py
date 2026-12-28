"""Container's threshold route, its packed lookup and its layouts."""

import random
from itertools import pairwise

import pytest

import esolangs
from esolangs.generation.grid import grid_width
from esolangs.generation.wrap import align_fields, balance_score
from esolangs.languages.container import generator as boolean
from esolangs.languages.container.generator import (
    _narrow_rule_parts,
    _narrow_rules,
)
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
    def test_wide_tables_decode_every_row_inside_a_tick_budget(self) -> None:
        """A dense table decodes every row by the final scheduled tick."""
        rng = random.Random(20260922)
        for n in (7, 8):
            table = "".join(rng.choice("01") for _ in range(1 << n))
            assert table.count("1") > (1 << n) // 4, "not a dense table"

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
        assert len(boolean.container("0" * 8)) == 65  # 856 unpruned

    @pytest.mark.parametrize("table", ["11111110", "11111111", "1110", "0111"])
    def test_complemented_tables_still_compute(self, table: str) -> None:
        """The inverted form answers the original table."""
        n = (len(table) - 1).bit_length()
        program = boolean.container(table)
        for combo in range(2**n):
            bits = row_bits(combo, n)
            got = run_container(program, [str(b) for b in bits])
            assert got == str(int(table[combo])), f"inputs {bits}"


@pytest.mark.parametrize("table", ["01" * 64])
def test_narrow_balance_regime_edge_executes(table) -> None:
    """The smallest tables reaching an otherwise-untaken balance arm."""
    balanced = esolangs.generate("Container", table, balance=True).source
    assert _evaluate("Container", balanced, inputs=len(table).bit_length() - 1) == table


def test_balance_admits_blocks_from_four_inputs(monkeypatch) -> None:
    built = []
    blocks = boolean._blocks

    def observe(table):
        program = blocks(table)
        built.append(program)
        return program

    monkeypatch.setattr(boolean, "_blocks", observe)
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
    # The state walk and the period decode (124, 552, 12) draw smaller still.
    monkeypatch.setattr(boolean, "_walks", lambda *_: [])
    full = esolangs.generate("Container", table, balance=True).source
    monkeypatch.setattr(boolean, "_period_program", lambda *_: None)
    balanced = esolangs.generate("Container", table, balance=True).source
    assert balance_score(full) == (124, 552, 12)
    assert balance_score(balanced) == (154, 770, 12)
    assert _evaluate("Container", balanced, inputs=8) == table
    from esolangs.languages.container.interpreter import _Machine

    io = ScriptedIO("11111111")
    steps, _ = measure_run(_Machine(balanced.splitlines(), io), limit=64)
    assert steps == 42  # 39 held ticks, then one a set bit.
    assert io.getvalue() == table[-1]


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
            assert len(program) == 65 + (n > 9)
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
    assert (
        three_input_corpus_size("Container") == 45615
    )  # 45617 before the period decode


@pytest.mark.parametrize("n", [2, 4, 6])
def test_balanced_conditions_share_a_column(n: int) -> None:
    """Every rule's condition starts in one column, after its padded delta."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    lines = esolangs.generate("Container", table, balance=True).source.split("\n")
    rules = [line for line in lines if " " in line]
    assert len({line.rindex(" ") for line in rules}) == 1
    assert any(line.startswith(" ") for line in rules)
    assert any(line.lstrip().startswith("-") for line in rules)
