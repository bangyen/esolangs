"""Tests for the kxgxyo interpreter."""

import random
from pathlib import Path

import pytest

import esolangs
from esolangs.debugger import make_debugger
from esolangs.exceptions import HaltError
from esolangs.generation.lookup import de_bruijn
from esolangs.generation.projection import input_weights
from esolangs.languages.kxgxyo.interpreter import _execute, _Machine
from esolangs.languages.kxgxyo.lookup import eight_rows, four_rows, weighted_kxgxyo
from esolangs.languages.kxgxyo.tests import kxgxyo_model as model
from esolangs.runtime._lifecycle import Completion
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.generator_support import assert_two_classes_of_six
from tests.support.witness_tables import row_bits


def _run(code: str, stdin: str = "") -> tuple[str, Completion]:
    io = ScriptedIO(stdin)
    report = _execute(code, io)
    return io.getvalue(), report.kind


def _stack_after(code: str, steps: int, stdin: str = "") -> list[int]:
    machine = _Machine(code, ScriptedIO(stdin))
    for _ in range(steps):
        machine.step()
    return machine.stack


def test_page_stack_example_sums_to_twelve() -> None:
    """The page: ``k 5 k 7 x`` results in ``[12]``."""
    assert _stack_after("k 5\nk 7\nx", 3) == [12]


def test_page_loop_example_keeps_adding_to_the_peeked_top() -> None:
    """The page's ``k 3 z k 1 x r`` never terminates: ``z`` leaves the 3."""
    machine = _Machine("k 3\nz\nk 1\nx\nr", ScriptedIO())
    for _ in range(1 + 4 * 10):
        machine.step()
    assert not machine.halted
    assert machine.stack == [13]


def test_zero_test_peeks() -> None:
    assert _stack_after("k 0 z k 1 r k 2", 3) == [0, 2]


def test_print_and_halt() -> None:
    assert _run("k 72 y k 105 y") == ("Hi", Completion.HALTED)


def test_duplicate_discard_and_negative_literal() -> None:
    assert _stack_after("k -4 g g o x", 5) == [-8]


def test_input_reads_codes_and_eof_pushes_zero() -> None:
    assert _stack_after("a a a", 3, "A") == [65, 0, 0]


def test_comments_run_to_the_end_of_the_line() -> None:
    assert _run("k 49 # y y y\ny") == ("1", Completion.HALTED)
    # A comment begins at its ``#``, even against a token.
    assert _run("k 49# y y y\ny#") == ("1", Completion.HALTED)


def test_an_empty_spin_is_an_exact_repeat() -> None:
    assert _run("k 49 g y z r") == ("1", Completion.PERIODIC)


def test_a_push_pop_loop_is_an_exact_repeat() -> None:
    assert _run("k 1 z k 5 o r")[1] is Completion.PERIODIC


@pytest.mark.parametrize(
    ("code", "message"),
    [
        ("q", "unknown instruction"),
        ("K 1", "unknown instruction"),
        ("kx", "unknown instruction"),
        ("k", "needs a decimal integer"),
        ("k x", "needs a decimal integer"),
        ("k 1.5", "needs a decimal integer"),
        ("z", "unmatched 'z'"),
        ("z z r", "unmatched 'z'"),
        ("r", "unmatched 'r'"),
    ],
)
def test_malformed_programs_are_rejected(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        _run(code)


@pytest.mark.parametrize("code", ["x", "k 1 x", "g", "y", "o", "z r", "k -1 y"])
def test_short_stacks_and_unprintable_values_halt(code: str) -> None:
    with pytest.raises(HaltError):
        _run(code)


@pytest.mark.parametrize("row", range(4))
def test_generated_spin_carries_replayable_cycle_evidence(row: int) -> None:
    """The run ends at an exact repeat the debugger reproduces step for step."""
    table = "0110"
    bits = [row >> 1, row & 1]
    program = esolangs.generate("kxgxyo", table)
    stdin = esolangs.encode_inputs("kxgxyo", bits, truth_table=table)
    result = esolangs.run("kxgxyo", program, stdin=stdin).unwrap()
    assert esolangs.read_answer("kxgxyo", result.output) == table[row]
    cycle = result.completion.cycle
    assert result.completion.kind is Completion.PERIODIC
    assert cycle is not None
    debugger = make_debugger("kxgxyo", program, stdin=stdin)
    for _ in range(cycle.first_pass):
        debugger.step()
    assert debugger.snapshot() == cycle.state
    for _ in range(cycle.repeat_pass - cycle.first_pass):
        debugger.step()
    assert debugger.snapshot() == cycle.state
    assert not debugger.halted


def test_repeat_keys_are_equal_exactly_when_snapshots_are() -> None:
    """A rebuilt equal stack gets its old key; a different one does not."""
    for code in (
        "k 1 z g o k 2 o r",
        "k 3 z k -1 x r o k 3 k 3 o",
        "a a x g y z g o r",
    ):
        machine = _Machine(code, ScriptedIO("01"))
        keys: dict[object, object] = {}
        snapshots: dict[object, object] = {}
        for _ in range(60):
            key, snapshot = machine.repeat_key(), machine.snapshot()
            assert keys.setdefault(key, snapshot) == snapshot
            assert snapshots.setdefault(snapshot, key) == key
            machine.step()
        assert len(keys) < 60


def test_a_printing_loop_stops_at_its_first_repeat_with_or_without_a_limit() -> None:
    """The runner's own doubling checkpoint printed ``AAAA``."""
    limits = esolangs.ExecutionLimits(max_steps=1000)
    code = "k 65 z g y g y r"
    whole = esolangs.run("kxgxyo", code).unwrap()
    bounded = esolangs.run("kxgxyo", code, limits=limits).unwrap()
    assert whole.output == bounded.output == "AA"
    assert whole.completion == bounded.completion


def _answers(program: str, n: int, rows: list[int]) -> str:
    """Return the digits printed on ``rows``; every run ends at a repeat."""
    out = ""
    for row in rows:
        stdin = esolangs.encode_inputs("kxgxyo", row_bits(row, n))
        result = esolangs.run("kxgxyo", program, stdin=stdin).unwrap()
        assert result.completion.kind is Completion.PERIODIC
        assert result.input_reads == n
        out += result.output
    return out


@pytest.mark.parametrize("n", [5, 6, 7])
def test_lookup_answers_every_row(n: int) -> None:
    """Every group width, alone and with an ignored input, also among the last three."""
    rng = random.Random(n)
    core = "".join(rng.choices("01", k=1 << n))
    ignored = [
        "".join(
            core[(row >> at + 1 << at) | row & (1 << at) - 1] for row in range(2 << n)
        )
        for at in range(4)
    ]
    for table in (core, *ignored):
        arity = len(table).bit_length() - 1
        for lookup in (four_rows, eight_rows):
            program = lookup(*input_weights(table, arity))
            assert program is not None
            rows = rng.sample(range(len(table)), min(len(table), 48))
            assert _answers(program, arity, rows) == "".join(table[r] for r in rows)


def test_weighted_sums_answer_every_row() -> None:
    """a < b takes b's bits off a's, an ignored input before and between."""
    table = "".join(str(int((row >> 3 & 3) < (row & 3))) for row in range(64))
    program = weighted_kxgxyo(*input_weights(table, 6))
    assert program is not None
    assert " k -2 x k 0 r o" in program
    assert _answers(program, 6, [*range(64)]) == table
    # Positive control: the sum started one off.
    head, start, rest = program.split(" ", 2)
    off = f"{head} {int(start) + 1} {rest}"
    assert _answers(off, 6, [*range(64)]) != table


@pytest.mark.parametrize("order", [1, 2, 4, 8])
def test_de_bruijn_string_holds_every_word_once(order: int) -> None:
    string = de_bruijn(order)
    words = {string[i : i + order] for i in range(1 << order)}
    assert (len(words), len(string)) == (1 << order, (1 << order) + order - 1)


@pytest.mark.medium
def test_two_classes_of_six_are_counted() -> None:
    assert_two_classes_of_six("kxgxyo", 970)
    _check_walks()


def _check_walks() -> None:
    """Walks answer every row, ignored inputs among them."""
    from esolangs.languages.kxgxyo.walk import walked

    for rule, size in (
        (lambda row: row & row >> 1 > 0, 283),
        (lambda row: row & 5 == 5, None),
        (lambda row: (row & 0b110110).bit_count() % 3 == 1, None),
    ):
        table = "".join(str(int(rule(row))) for row in range(1 << 12))
        if size is not None:
            assert len(esolangs.generate("kxgxyo", table).source) == size
        for n in (1, 3, 6):
            code = walked(table[: 1 << n], n)
            assert code is not None
            for row in range(1 << n):
                stdin = esolangs.encode_inputs("kxgxyo", row_bits(row, n))
                output = esolangs.run("kxgxyo", code, stdin=stdin).unwrap().output
                assert esolangs.read_answer("kxgxyo", output) == table[row], (n, row)


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    examples = [
        "k 5 k 7 x",
        "k 3 z k 1 x r",
        " ".join((Path(__file__).parents[1] / "kxgxyo.txt").read_text().split()),
    ]
    corpus = [*model.programs(201297, 1500, examples), *generated("kxgxyo", 1, 60)]
    # Control: a copy whose `x` subtracts.
    broken = broken_copy(model, "stack[-1] += b", "stack[-1] -= b")
    kinds = match_model("kxgxyo", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100
