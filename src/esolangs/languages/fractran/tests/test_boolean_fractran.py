"""fractran generator tests."""

from collections.abc import Iterator

import pytest

import esolangs
from esolangs import run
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
    # Parity ships as a sum; the diagram is still built for the rest.
    parity = boolean._diagram("".join(str(r.bit_count() & 1) for r in range(32)), 5)
    parity = str(parity.source)
    assert "^1 " not in parity
    assert "^1*" not in parity
    # A root, two nodes a level below it: two fractions a node.
    assert len(parity.split()) - 1 == 2 * (2 * 5 - 1)
    tables = [format(i, "08b") for i in range(256)]
    assert sum(len(boolean.fractran(t)) for t in tables) == 11_386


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
    assert sum(_fractran_steps(boolean.fractran(t), 3) for t in tables) == 5_793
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


@pytest.mark.parametrize(("relation", "size"), [("a < b", 113), ("a == b", 120)])
def test_a_comparison_weighs_its_operands_against_each_other(
    relation: str, size: int
) -> None:
    rows = [(row >> 4, row & 15) for row in range(256)]
    table = "".join("01"[a < b if relation == "a < b" else a == b] for a, b in rows)
    assert len(fractran(table)) == size
    assert evaluate_generated("FRACTRAN", table) == table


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


@pytest.mark.parametrize("program", ["", "1 22 333 4444"])
def test_nonuniform_cells_retain_tokens(program: str) -> None:
    balanced = balance_program(program, "fractran")
    assert balanced.split() == program.split()
    assert balance_score(balanced) <= balance_score(program)


def test_a_request_as_wide_as_the_widest_token_keeps_the_plain_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """At width == the widest token the plain build stands; no swap is tried."""
    monkeypatch.setattr(boolean, "_summed", lambda *_: None)
    assert fractran("0100", 10) == "11*3^$*5^$\n2/35 1/7\n1/33 7/11\n1/5"


def test_balanced_width_bounds_stop_below_the_widest_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The balance regimes cap at the widest token minus one, not above it."""
    monkeypatch.setattr(boolean, "_summed", lambda *_: None)
    monkeypatch.setattr(boolean, "_DIRECT", False)
    table = "0100110000110100000110010110110100111010011101100010000011011111"
    program = esolangs.generate("FRACTRAN", table, balance=True)
    rows = program.source.split("\n")
    assert (len(program.source), len(rows), max(map(len, rows))) == (434, 15, 31)
    assert _evaluate("FRACTRAN", program, inputs=6) == table


def _check_native_constants() -> None:

    for n, bit, _options, template in constant_artifacts("FRACTRAN", range(1, 13)):
        assert len(runs(template.source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n)) == n
        assert len(template.source.split()) == 2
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


@pytest.mark.parametrize(
    # The direct route ships n=5..10: rows of about 2^16 steps.
    "n",
    [
        *(pytest.param(n, marks=pytest.mark.medium) for n in range(5, 11)),
        *range(11, 16),
    ],
)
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

    monkeypatch.setattr(boolean, "_summed", lambda *_: None)
    monkeypatch.setattr(boolean, "_DIRECT", False)
    seed = TableWitness(6, "random", 1847).table()
    kept = "0" * 9 + "1" + "0" * 8 + seed[18:63] + "1"
    table = "".join(kept[((i >> 2) & 0b111000) | ((i >> 1) & 7)] for i in range(512))
    template = fractran(table)
    assert template.split()[0].split("*").count("1^$") == 3
    # The first two words are zeros, so their fraction only takes the address.
    assert " 1/5^24 " in template
    for row, answer in enumerate(table):
        code = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * 9, _bits(row, 9))
        io = ScriptedIO()
        measure_run(_Machine(code, io), limit=1000)
        assert io.getvalue() == str(1 + int(answer))


@pytest.mark.medium
@pytest.mark.parametrize("repeat", [1, 2])
def test_packed_words_answer_every_row(repeat: int) -> None:
    """Doubling each answer adds an ignored last input; both decoders answer.

    The halving decoder beats the per-bit one; the direct route beats both.
    """
    from esolangs.generation.projection import essential_inputs
    from scripts.docs.evidence import TableWitness

    table = TableWitness(8, "random", 1847).table()
    table = "".join(answer * repeat for answer in table)
    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    per_bit = boolean._addressed(table, used, n)
    halved = boolean._halved(table, used, n)
    assert per_bit is not None
    assert halved is not None
    assert len(fractran(table)) < len(halved.source) < len(per_bit.source)
    for row, answer in enumerate(table):
        code = fill_runs(
            per_bit.source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, _bits(row, n)
        )
        io = ScriptedIO()
        measure_run(_Machine(code, io), limit=1000)
        assert io.getvalue() == str(1 + int(answer)), row


@pytest.mark.medium
def test_the_halving_decoder_answers_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Direct route off, a sparse n=7 table ships the halving decoder; rows answer.

    Its words hold few set bits, so the whole table runs in 184,304 steps
    where random 1847 at n=8 takes up to 45,945 a row.
    """
    import random

    from esolangs.generation.projection import essential_inputs

    monkeypatch.setattr(boolean, "_DIRECT", False)
    rng = random.Random(7)
    table = "".join("1" if rng.random() < 0.1 else "0" for _ in range(128))
    halved = boolean._halved(table, essential_inputs(table, 7), 7)
    assert halved is not None
    assert fractran(table) == halved.source
    for row, answer in enumerate(table):
        code = fill_runs(
            halved.source, TEMPLATE_CHAR, [FRACTRAN_PAIR] * 7, _bits(row, 7)
        )
        io = ScriptedIO()
        machine = _Machine(code, io)
        for _ in range(50_000):
            if machine.halted:
                break
            machine.step()
        assert io.getvalue() == str(1 + int(answer)), row


def test_a_symmetric_table_counts_its_inputs_on_one_prime() -> None:
    """Majority of 12 is 57 chars; a count over inputs 0, 2, 3 of 4 is right."""
    majority = "".join("01"[2 * row.bit_count() > 12] for row in range(1 << 12))
    assert len(fractran(majority)) == 57
    for profile in range(16):
        answers = format(profile, "04b")
        table = "".join(answers[(row & 0b1011).bit_count()] for row in range(16))
        assert evaluate_generated("FRACTRAN", table) == table


def _direct_rows(table: str, rows: list[int]) -> str:
    """Return the shipped program, checking it is the direct route's, and run rows."""
    from esolangs.generation.projection import essential_inputs

    n = len(table).bit_length() - 1
    direct = boolean._direct(table, essential_inputs(table, n), n)
    assert direct is not None
    template = fractran(table)
    assert template == direct.source
    for row in rows:
        code = fill_runs(template, TEMPLATE_CHAR, [FRACTRAN_PAIR] * n, _bits(row, n))
        io = ScriptedIO()
        run_fractran(code, io)
        # Exactly 1 or 2: an input factor left unread would stay in the integer.
        assert io.getvalue() == str(1 + int(table[row])), row
    return template


@pytest.mark.medium
def test_one_word_goes_straight_onto_three() -> None:
    """Random 1847 at n=8 ships the direct route: 35 holds 5 and the group's 7.

    The four low inputs put twice the offset on 5 (25 a power slot), the high
    four count the group on 7 (7 and 49 power slots), and each of 16 fractions
    ``3^word/7^(g + 1)`` fires on its group alone.
    """
    from scripts.docs.evidence import TableWitness

    table = TableWitness(8, "random", 1847).table()
    template = _direct_rows(table, [0, 85, 170, 255])
    root, *fractions = template.split()
    assert root.startswith("35*")
    assert "*7^$" in root
    assert "*49^$" in root
    assert "*25^$" in root
    assert sum(f.split("/")[1].startswith("7^") for f in fractions) == 15


@pytest.mark.slow
@pytest.mark.parametrize("off", ["", "_GROUP", "_POWERS"])
def test_the_direct_route_answers_every_row(
    off: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every row of an n=5 table the direct route ships, each piece on and off."""
    if off:
        monkeypatch.setattr(boolean, off, False)
    table = "11011111100100101001101110111000"  # random.Random(0), 32 choices
    _direct_rows(table, list(range(32)))
