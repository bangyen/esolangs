"""Interpreter and Boolean generator tests for OwO."""

from __future__ import annotations

from random import Random

import pytest

import esolangs
from esolangs.exceptions import InputExhaustedError
from esolangs.languages.owo.generator import owo
from esolangs.languages.owo.interpreter import _advance, _compile, _State
from esolangs.languages.owo.tests import owo_model as model
from tests.interpreters.oracle_support import broken_copy, generated, match_model

_XKCD = ">->->->->->->" * 52 + ".!"


def test_xkcd_random_number_example_prints_4() -> None:
    """The wiki's XKCD Random Number program cycles 7 cells 52 times and prints 4."""
    result = esolangs.run("OwO", _XKCD, stdin="")
    assert result.observation.output == "4"


def test_commands_skip_wrap_and_eof() -> None:
    """Check >, -, /, ., , and EOF handling."""
    # , reads ASCII, - decrements, . prints mod 256, ! halts; comments ignored.
    assert esolangs.run("OwO", "echo:,-.! ", stdin="B").observation.output == "A"
    # / skips to after the next / when cell is 0; does not skip when nonzero.
    assert esolangs.run("OwO", "/,!/,.!", stdin="A").observation.output == "A"
    # - clamps at 0 on nonnegative integer cells.
    assert esolangs.run("OwO", "---/!.!").observation.output == ""
    # Unpaired / wraps around the implicit infinite loop cleanly.
    assert esolangs.run("OwO", "/!").observation.output == ""
    # , at EOF raises InputExhaustedError.
    with pytest.raises(InputExhaustedError):
        esolangs.run("OwO", ",!", stdin="").unwrap()


def test_the_pages_increment_needs_the_clamp() -> None:
    """The page's INCA, on its 5 cells, decrements a 0 and still adds one."""
    program = _compile(">->-/>->-/>->->>->->->/->->->-->->->-" * 3)
    state = _State(0, 0, (0,) * 5, done=False)
    at_zero = 0
    while True:
        zero = program.ops[state.pc] == "-" and not state.cells[state.pointer]
        at_zero += zero
        before = state.pc
        state, _ = _advance(state, program)
        if state.pc < before:
            break
    assert at_zero
    assert state.cells == (3, 0, 0, 0, 0)


def test_ignored_inputs_and_a_long_index() -> None:
    """Ignored inputs anywhere, and an index past the first input's 48."""
    core = format(Random(5).getrandbits(16), "016b")
    for low in range(5):  # rows ignore the input worth 2^low
        wide = "".join(core[r >> low + 1 << low | r % (1 << low)] for r in range(32))
        program = owo(wide)
        for row in range(32):
            result = esolangs.run("OwO", program, stdin=format(row, "05b"))
            assert result.observation.output == wide[row]
    table = format(Random(1847).getrandbits(1 << 10), "01024b")
    program = owo(table)
    for row in (0, 1, 2, 3, 7, 341, 515, 1022, 1023):
        result = esolangs.run("OwO", program, stdin=format(row, "010b"))
        assert result.observation.output == table[row]


def test_all_truth_tables_through_n3_and_open_edge_independence() -> None:
    """Tables through n=3 run without wrapping /."""
    for n in (1, 2, 3):
        rows = 1 << n
        masks = range(1 << rows) if n <= 2 else range(0, 1 << rows, 17)
        for mask in masks:
            table = format(mask, f"0{rows}b")
            program = owo(table)
            compiled = _compile(program)
            for row in range(rows):
                bits = format(row, f"0{n}b")
                state = _State(0, 0, (0,) * 7, done=False)
                cursor = 0
                out: list[str] = []
                while not state.done:
                    op = compiled.ops[state.pc]
                    if op == "/" and state.cells[state.pointer] == 0:
                        assert compiled.next_slash[state.pc] > state.pc
                    byte = ord(bits[cursor]) if op == "," else None
                    if op == ",":
                        cursor += 1
                    state, ch = _advance(state, compiled, byte)
                    if ch is not None:
                        out.append(ch)
                assert "".join(out) == table[row]
                assert cursor == n


def test_parity_random_and_constant_tables_at_n4() -> None:
    """n=4 parity, random, constant and ignored-input tables compute every row."""
    parity = "".join(str(r.bit_count() & 1) for r in range(16))
    rand = format(Random(1847).getrandbits(16), "016b")
    for table in (parity, rand, "0" * 16, "1" * 16, "01" * 8):
        program = owo(table)
        for row in range(16):
            result = esolangs.run("OwO", program, stdin=format(row, "04b"))
            assert result.observation.output == table[row]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-19) agrees on random, mutated and generated programs."""
    examples = [
        _XKCD,
        ">->-/>->-/>->->>->->->/->->->-->->->-",
        ">->-/>->-/>->->->>->->/->->->-->->->-",
        ">->-/>->-/>->->->->>->/->-",
        ">->-/>->-/!/>-",
    ]
    corpus = [*model.programs(207377, 1500, examples), *generated("OwO", 1, 60)]
    # Control: a copy whose `>` increments before it moves.
    broken = broken_copy(
        model,
        "            p = (p + 1) % cells\n            tape[p] += 1",
        "            tape[p] += 1\n            p = (p + 1) % cells",
    )
    kinds = match_model("OwO", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"], kinds["cap"], kinds["eof"]) > 100
    assert kinds["caught"] > 300
