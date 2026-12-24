"""fractran generator tests."""

from collections.abc import Iterator

import pytest

import esolangs
from esolangs import run, serialization
from esolangs._bindings import TEMPLATE_CHAR, fill_runs, runs
from esolangs.generation.reflow import balance_program
from esolangs.generation.wrap import balance_score
from esolangs.languages.fractran import generator as boolean
from esolangs.languages.fractran.descriptor import PAIR as FRACTRAN_PAIR
from esolangs.languages.fractran.generator import fractran
from esolangs.languages.fractran.interpreter import _Machine
from esolangs.languages.fractran.interpreter import run as run_fractran
from esolangs.runtime._vm_adapter import _capture_workspace
from esolangs.runtime.io import ScriptedIO
from esolangs.vm import make_vm
from scripts.benchmark import WrittenState
from tests.generators.reader_support import _TABLES
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    constant_artifacts,
    evaluate_generated,
    measure_run,
)
from tests.support.witness_tables import row_bits as _bits
from tests.support.witness_tables import witnesses


def _fractran_answers(table: str) -> Iterator[str]:
    """Run each filled row of one template with fresh interpreter state."""
    n = len(table).bit_length() - 1
    template = boolean.fractran(table)
    for row in range(1 << n):
        program = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, _bits(row, n))
        io = ScriptedIO("")
        run_fractran(program, io)
        yield io.getvalue()


@pytest.mark.parametrize("table", _TABLES)
def test_fractran_answers_every_row(table: str) -> None:
    for bit, actual in zip(table, _fractran_answers(table), strict=True):
        assert actual == ("2" if bit == "1" else "1"), table


@pytest.mark.slow
def test_fractran_answers_every_table_to_three_inputs() -> None:
    """Together with the fast corpus, exhaust every table and row through n=3."""
    for n in (1, 2, 3):
        for value in range(2 ** (2**n)):
            table = f"{value:0{2**n}b}"
            if table in _TABLES:
                continue
            for bit, actual in zip(table, _fractran_answers(table), strict=True):
                assert actual == ("2" if bit == "1" else "1"), table


def test_fractran_shares_equal_subtables() -> None:
    """No ``p^1``; parity at five inputs needs only 2n - 1 nodes, not 2**n - 1."""
    assert_analysis_complement("FRACTRAN", "reduced_diagram")
    # Parity ships on one shared prime; the diagram is still built for the rest.
    parity = boolean._plain("".join(str(r.bit_count() & 1) for r in range(32)), 5)
    parity = str(parity.source)
    assert "^1 " not in parity
    assert "^1*" not in parity
    # A root, two nodes a level below it: two fractions a node.
    assert len(parity.split()) - 1 == 2 * (2 * 5 - 1)
    tables = [format(i, "08b") for i in range(256)]
    assert sum(len(boolean.fractran(t)) for t in tables) == 9_372


def _fractran_steps(template: str, n: int) -> int:
    """Return the steps every row of ``template`` runs to its halt, summed."""
    steps = 0
    for row in range(2**n):
        program = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, _bits(row, n))
        machine = _Machine(program, ScriptedIO(""))
        while not machine.halted:
            machine.step()
            steps += 1
    return steps


@pytest.mark.medium
def test_fractran_command_bounds() -> None:
    """Check the three-input corpus, bank bounds and constant clears."""
    _check_native_constants()
    tables = [format(i, "08b") for i in range(256)]
    assert sum(_fractran_steps(boolean.fractran(t), 3) for t in tables) == 5_101
    for n in range(1, 8):
        # The machine's count includes the step that finds it halted.
        # One clear per set input, then the halt: 1 + popcount per row.
        constant = _fractran_steps(boolean.fractran("1" * 2**n), n)
        assert constant == 2**n + n * 2 ** (n - 1)


def test_fractran_programs_are_indexed() -> None:
    """Every base is a prime the interpreter sieves, so no run scans the list."""
    from esolangs.languages.fractran.interpreter.index import compile_index

    for n in range(1, 11):
        table = "".join(str((row * 2654435761 >> 7) & 1) for row in range(2**n))
        program = fill_runs(
            boolean.fractran(table), TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, [1] * n
        )
        assert compile_index(program) is not None, n


@pytest.mark.parametrize(("relation", "size"), [("a < b", 92), ("a == b", 99)])
def test_a_comparison_weighs_its_operands_against_each_other(
    relation: str, size: int
) -> None:
    rows = [(row >> 4, row & 15) for row in range(256)]
    table = "".join("01"[a < b if relation == "a < b" else a == b] for a, b in rows)
    assert len(fractran(table)) == size
    assert evaluate_generated("FRACTRAN", table) == table


def test_a_run_longer_than_the_least_counts_is_cut() -> None:
    """One fraction for the run 2..5 would leave up to three 3s, not all drained."""
    counts = "0011110"
    source = boolean._counted((1,) * 6, counts).source
    assert " 1/3^6 2/3^4 2/3^2 1/3" in source
    for total in range(7):
        bits = [int(i < total) for i in range(6)]
        program = fill_runs(source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * 6, bits)
        output = run("FRACTRAN", program).unwrap().output
        assert esolangs.read_answer("FRACTRAN", output) == counts[total]


@pytest.mark.parametrize("least", [5, 723])
def test_fractran_class_counts_stay_indexed_and_drain_in_strides(least: int) -> None:
    """Six classes of two weigh up to 243 each: a drain one 3 at a time takes 728."""
    from esolangs.languages.fractran.interpreter.index import compile_index

    weights = tuple(3 ** (5 - i // 2) for i in range(12))
    counts = "0" * least + "1" * (729 - least)
    layout = boolean._counted(weights, counts)
    for bits in ([0] * 12, [1] * 12, [1] * 11 + [0], [0, 1] * 6, [0] * 8 + [1] * 4):
        program = fill_runs(layout.source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * 12, bits)
        assert compile_index(program) is not None
        machine = _Machine(program, ScriptedIO(""))
        steps = 0
        while not machine.halted:
            machine.step()
            steps += 1
        assert steps <= 60
        total = sum(w * bit for w, bit in zip(weights, bits, strict=True))
        output = run("FRACTRAN", program).unwrap().output
        assert esolangs.read_answer("FRACTRAN", output) == counts[total]


@pytest.mark.parametrize("width", [1, 4, 9, 40, 80])
def test_fractran_phase_parity_witness_tables(width: int) -> None:

    for n in range(1, 4):
        for table in witnesses(n):
            assert evaluate_generated("FRACTRAN", table, width=width) == table


def test_fractran_parity_two_executes_at_every_width() -> None:
    for width in (1, 4, 8, 9, 80):
        for restored in (False, True):
            template = esolangs.generate("FRACTRAN", "0110", width=width)
            if restored:
                template = serialization.from_json(
                    "FRACTRAN", serialization.to_json("FRACTRAN", template)
                )
            for row, expected in enumerate("0110"):
                program = esolangs.Language("FRACTRAN").instantiate(
                    template, [row // 2, row % 2], truth_table="0110"
                )
                assert (
                    esolangs.read_answer(
                        "FRACTRAN", run("FRACTRAN", program).unwrap().output
                    )
                    == expected
                )
            with pytest.raises(esolangs.TemplateError, match="not the template"):
                esolangs.Language("FRACTRAN").instantiate(
                    template, [0, 1], truth_table="0001"
                )


@pytest.mark.parametrize("n", [4, 5, 6])
def test_fractran_phase_parity_retains_larger_layout_execution(n: int) -> None:

    table = "".join(str(row.bit_count() % 2) for row in range(2**n))
    for width in [1, 4, 80]:
        program = esolangs.generate("FRACTRAN", table, width=width)
        for row in [0, 1, 2**n // 3, 2**n - 1]:
            bits = list(map(int, format(row, f"0{n}b")))
            filled = esolangs.Language("FRACTRAN").instantiate(program, bits)
            assert (
                esolangs.read_answer(
                    "FRACTRAN", run("FRACTRAN", filled).unwrap().output
                )
                == table[row]
            )


@pytest.mark.parametrize("program", ["", "1 22 333 4444"])
def test_nonuniform_cells_retain_tokens(program: str) -> None:
    balanced = balance_program(program, "fractran")
    assert balanced.split() == program.split()
    assert balance_score(balanced) <= balance_score(program)


def test_a_request_as_wide_as_the_widest_token_keeps_the_plain_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """At width == the widest token the plain build stands; no swap is tried."""
    monkeypatch.setattr(boolean, "_count_layouts", lambda *_: iter(()))
    assert fractran("0100", 10) == "11*3^$*5^$\n2/35 1/7\n1/33 7/11\n1/5"


def test_balanced_width_bounds_stop_below_the_widest_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The balance regimes cap at the widest token minus one, not above it."""
    monkeypatch.setattr(boolean, "_count_layouts", lambda *_: iter(()))
    monkeypatch.setattr(boolean, "_split_layouts", lambda *_: iter(()))
    # In step this table is a shorter diagram, which would ship instead.
    monkeypatch.setattr(boolean, "folding_orders", lambda _: [list(range(6))])
    table = "0100110000110100000110010110110100111010011101100010000011011111"
    program = esolangs.generate("FRACTRAN", table, balance=True)
    rows = program.source.split("\n")
    assert (len(program.source), len(rows), max(map(len, rows))) == (434, 15, 31)
    assert _evaluate("FRACTRAN", program, inputs=6) == table


def test_fractran_parity_two_balances_and_executes() -> None:
    template = esolangs.generate("FRACTRAN", "0110", width=4)
    balanced = esolangs.generate("FRACTRAN", "0110", balance=True)
    assert _evaluate("FRACTRAN", template, inputs=2) == "0110"
    assert _evaluate("FRACTRAN", balanced, inputs=2) == "0110"


def _check_native_constants() -> None:

    for n, bit, _options, template in constant_artifacts("FRACTRAN", range(1, 13)):
        assert len(runs(template.source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n)) == n
        assert len(template.source.split()) == n + 1
        peak = 0
        sizes = set()
        for row in range(1 << n) if n <= 3 else (0, 1, (1 << n) - 1):
            bits = list(map(int, f"{row:0{n}b}"))
            program = esolangs.Language("FRACTRAN").instantiate(template, bits)
            sizes.add(len(program.source))
            machine = make_vm("FRACTRAN", program)
            written = WrittenState(_capture_workspace(machine))
            steps = 0
            while not machine.halted:
                machine.step()
                written.sample(_capture_workspace(machine))
                steps += 1
                assert steps <= n + 1
            assert steps == 1 + sum(bits)
            assert esolangs.read_answer("FRACTRAN", machine.output) == bit
            peak = max(peak, written.bits)
        assert len(sizes) == 1


@pytest.mark.parametrize("n", range(5, 16))
def test_tagged_table_answers_saved_rows(n: int) -> None:
    from esolangs.languages.fractran.tests.resource_witnesses import tagged_table
    from tests.support.generator_support import assert_saved_rows

    table = tagged_table(n)
    language = esolangs.Language("FRACTRAN")
    program = language.generate(table)
    assert_saved_rows(language, program, table, (0, table.index("1"), len(table) - 1))


@pytest.mark.medium
def test_projected_zero_unit_and_short_banks(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.docs.evidence import TableWitness

    monkeypatch.setattr(boolean, "_count_layouts", lambda *_: iter(()))
    monkeypatch.setattr(boolean, "_split_layouts", lambda *_: iter(()))
    # In step this table is a shorter diagram, which would ship instead.
    monkeypatch.setattr(boolean, "folding_orders", lambda _: [list(range(9))])
    seed = TableWitness(6, "random", 1847).table()
    kept = "0" * 9 + "1" + "0" * 8 + seed[18:63] + "1"
    table = "".join(kept[((i >> 2) & 0b111000) | ((i >> 1) & 7)] for i in range(512))
    template = fractran(table)
    assert template.split()[0].split("*").count("1^$") == 3
    assert " 3/5^36 1/5^18 " in template
    peak_steps = peak_bits = 0
    for row, answer in enumerate(table):
        code = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * 9, _bits(row, 9))
        io = ScriptedIO()
        steps, written = measure_run(_Machine(code, io), limit=24)
        assert io.getvalue() == str(1 + int(answer))
        peak_steps = max(peak_steps, steps)
        peak_bits = max(peak_bits, written.bits)


@pytest.mark.medium
@pytest.mark.parametrize("repeat", [1, 2])
def test_chunked_words_answer_every_row(repeat: int) -> None:
    """Every row of an eight-input table, at the claimed steps and bits.

    Doubling each answer adds an ignored last input.
    """
    from scripts.docs.evidence import TableWitness

    table = TableWitness(8, "random", 1847).table()
    table = "".join(answer * repeat for answer in table)
    n = len(table).bit_length() - 1
    template = fractran(table)
    assert template.split()[1] == "5/13"  # the guard's restoring prime
    peak_steps = peak_bits = 0
    for row, answer in enumerate(table):
        code = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, _bits(row, n))
        io = ScriptedIO()
        steps, written = measure_run(_Machine(code, io), limit=1000)
        assert io.getvalue() == str(1 + int(answer)), row
        peak_steps = max(peak_steps, steps)
        peak_bits = max(peak_bits, written.bits)


def test_a_symmetric_table_counts_its_inputs_on_one_prime() -> None:
    """Majority of 12 is 57 chars; a count over inputs 0, 2, 3 of 4 is right."""
    majority = "".join("01"[2 * row.bit_count() > 12] for row in range(1 << 12))
    assert len(fractran(majority)) == 57
    for profile in range(16):
        answers = format(profile, "04b")
        table = "".join(answers[(row & 0b1011).bit_count()] for row in range(16))
        assert evaluate_generated("FRACTRAN", table) == table


def test_two_numbers_are_tested_in_step() -> None:
    """Whether a and b share no bit, then the parity of a & b, inputs 0 and 7 idle."""
    rules = (
        (lambda a, b: a & b == 0, 307),
        (lambda a, b: (a & b).bit_count() & 1, 355),
    )
    for rule, size in rules:
        table = "".join(
            "01"[bool(rule(row >> 7 & 63, row & 63))] for row in range(1 << 14)
        )
        artifact = esolangs.generate("FRACTRAN", table)
        assert len(artifact.source) == size
        # 1,021 is odd, so the rows meet both values of every input.
        for row in range(0, 1 << 14, 1021):
            bits = [row >> (13 - i) & 1 for i in range(14)]
            assert artifact.evaluate(bits).answer == table[row]
