"""Tests for the kxgxyo interpreter."""

import random
from typing import Any

import pytest

import esolangs
from esolangs.debugger import make_debugger
from esolangs.exceptions import HaltError
from esolangs.generation.lookup import de_bruijn
from esolangs.languages.kxgxyo.generator import kxgxyo
from esolangs.languages.kxgxyo.interpreter import _advance, _execute, _Machine, _parse
from esolangs.languages.kxgxyo.lookup import (
    _entries,
    _program,
    lookup_kxgxyo,
)
from esolangs.languages.kxgxyo.shared import shared_kxgxyo
from esolangs.runtime._lifecycle import Completion
from esolangs.runtime.io import ScriptedIO
from tests.support.generator_support import assert_two_classes_of_six
from tests.support.witness_tables import mod3_narrow, row_bits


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


@pytest.mark.medium
def test_zero_test_peeks_and_shared_programs_answer_either_way() -> None:
    assert _stack_after("k 0 z k 1 r k 2", 3) == [0, 2]
    _check_shared_route()


def _run_popping(program: str, bits: list[int]) -> str:
    """Run to the closing spin under the other reading: a zero test pops."""
    image = _parse(program)
    core: Any = (0, None, 0)
    out, inputs = [], (48 + bit for bit in bits)
    while core[0] < len(image.ops) - 2:
        op = image.ops[core[0]]
        if op in "xz" and core[2] < (2 if op == "x" else 1):
            return "short stack"
        nxt: Any
        nxt, char = _advance(core, image, next(inputs, 0) if op == "a" else None)
        if op == "z" and core[1][0] == 0:
            nxt = (nxt[0], nxt[1][1], nxt[2] - 1)
        out += [char] if char else []
        core = nxt
    return "".join(out)


def _check_shared_route() -> None:
    """A narrow table takes the shared route; its terms are its exact worst."""
    n, table = 16, mod3_narrow(16)
    program = shared_kxgxyo(table)
    assert program.startswith("k 0 ")
    assert len(program) <= 1509, len(program)
    for row in random.Random(16).sample(range(1 << n), 24):
        bits = row_bits(row, n)
        stdin = esolangs.encode_inputs("kxgxyo", bits, truth_table=table)
        result = esolangs.run("kxgxyo", program, stdin=stdin).unwrap()
        assert esolangs.read_answer("kxgxyo", result.output) == table[row]
        assert _run_popping(program, bits) == "01"[int(table[row])]
    # Positive control: one reservoir zero short, the popping reading fails.
    short = shared_kxgxyo(mod3_narrow(5)).replace("k 0 g ", "k 0 ", 1)
    answers = "".join(_run_popping(short, row_bits(row, 5)) for row in range(32))
    assert answers != mod3_narrow(5)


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


@pytest.mark.parametrize("n", [5, 6])
def test_lookup_answers_every_row_at_each_width(n: int) -> None:
    """Every entry and group width, an ignored input, and the exact bounds."""
    core = "".join(random.Random(n).choices("01", k=1 << n))
    ignored = "".join(core[(row >> 3 << 2) | row & 3] for row in range(2 << n))
    for table, weights in ((core, (1,) * n), (ignored, (1,) * (n - 2) + (0, 1, 1))):
        for m in range(4):
            entries, answer = _entries(core, m)
            for q in range(n - m + 1):
                program = _program(entries, answer, weights, q, m)
                for row in random.Random(q).sample(range(len(table)), 8):
                    bits = row_bits(row, len(weights))
                    stdin = esolangs.encode_inputs("kxgxyo", bits, truth_table=table)
                    result = esolangs.run("kxgxyo", program, stdin=stdin).unwrap()
                    assert result.output == table[row], (m, q, row)
                    assert result.completion.kind is Completion.PERIODIC
    program = kxgxyo(core)
    assert program == lookup_kxgxyo(core)


@pytest.mark.parametrize("order", [1, 2, 4, 8])
def test_de_bruijn_string_holds_every_word_once(order: int) -> None:
    string = de_bruijn(order)
    words = {string[i : i + order] for i in range(1 << order)}
    assert (len(words), len(string)) == (1 << order, (1 << order) + order - 1)


@pytest.mark.medium
def test_two_classes_of_six_are_counted() -> None:
    assert_two_classes_of_six("kxgxyo", 819)
    _check_walks()


def _check_walks() -> None:
    """Walks answer every row, ignored inputs among them."""
    from esolangs.languages.kxgxyo.walk import walked

    for rule, size in (
        (lambda row: row & row >> 1 > 0, 255),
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
