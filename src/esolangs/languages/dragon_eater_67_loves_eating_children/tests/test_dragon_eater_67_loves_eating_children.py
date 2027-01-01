"""Tests for the !dragon!eater!67!loves!eating!children! interpreter and generator."""

import random
from collections.abc import Callable
from itertools import product
from pathlib import Path

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.dragon_eater_67_loves_eating_children import chunks
from esolangs.languages.dragon_eater_67_loves_eating_children.generator import _tree
from esolangs.languages.dragon_eater_67_loves_eating_children.interpreter import (
    _Machine,
    run,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.tests import (
    dragon_eater_67_loves_eating_children_model as model,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.walk import walk_dragon
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

NAME = "!dragon!eater!67!loves!eating!children!"


def _dump(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_page_infinite_loop_example_never_halts() -> None:
    """The page's ``!^[]``: the parent's front is the non-empty start queue."""
    machine = _Machine("!^[]", ScriptedIO())
    for _ in range(1000):
        machine.step()
    assert not machine.halted
    # The loop body is empty: the state repeats exactly every two steps.
    first = machine.snapshot()
    machine.step()
    machine.step()
    assert machine.snapshot() == first


def test_enqueue_and_dump() -> None:
    assert _dump("") == "Queue: []\nPointer: 0"
    assert _dump("!!") == "Queue: [[][]]\nPointer: 0"


def test_descend_ascend_and_rotate() -> None:
    assert _dump("!v!^") == "Queue: [[[]]]\nPointer: 0"
    assert _dump("!v!^!.") == "Queue: [[][[]]]\nPointer: 0"
    assert _dump("!v!^!,") == "Queue: [[]]\nPointer: 0"


def test_swap_enqueues_the_second_queue_first() -> None:
    assert _dump("!v!^!;") == "Queue: [[][[]]]\nPointer: 0"


def test_duplicate_enqueues_independent_copies() -> None:
    assert _dump("!v!^:") == "Queue: [[[]][[]]]\nPointer: 0"
    # Growing the first copy leaves the second as it was.
    assert _dump("!v!^:v!^") == "Queue: [[[][]][[]]]\nPointer: 0"


def test_bracket_loops_while_the_front_is_non_empty() -> None:
    assert _dump("!![,]") == "Queue: [[][]]\nPointer: 0"
    assert _dump("!v!^![,]") == "Queue: [[]]\nPointer: 0"


def test_moving_above_the_start_queue_dumps_its_parent() -> None:
    assert _dump("^!") == "Queue: [[][]]\nPointer: 0"
    assert _dump("!^") == "Queue: [[[]]]\nPointer: 0"


def test_the_pointer_line_is_the_current_queue_depth() -> None:
    # Brackets are the queues' own notation; the depth below the outermost
    # queue marks the current one, always the front of the front ...
    assert _dump("!v") == "Queue: [[]]\nPointer: 1"
    assert _dump("!v!v") == "Queue: [[[]]]\nPointer: 2"
    assert _dump("!v!v^") == "Queue: [[[]]]\nPointer: 1"
    # Above the start queue, the new parent is the outermost and current.
    assert _dump("!v^^") == "Queue: [[[]]]\nPointer: 0"


def test_unknown_commands_take_no_step() -> None:
    assert _dump("! \n!") == "Queue: [[][]]\nPointer: 0"
    io = ScriptedIO()
    machine = _Machine("x!y z!w", io)
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert io.getvalue() == "Queue: [[][]]\nPointer: 0"
    assert steps == 3  # two enqueues and the dump


@pytest.mark.parametrize(
    ("code", "message"),
    [("[", r"unmatched \["), ("]", r"unmatched \]")],
)
def test_malformed_programs_are_rejected(code: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        run(code, ScriptedIO())


@pytest.mark.parametrize("code", [",", ".", ":", "!;", "v", "[]", "!,[]"])
def test_too_few_queues_halt(code: str) -> None:
    with pytest.raises(HaltError, match="empty queue"):
        run(code, ScriptedIO())


@pytest.mark.medium
@pytest.mark.parametrize("n", [1, 2, 3])
def test_generated_programs_answer_every_table(n: int) -> None:
    language = esolangs.Language(NAME)
    for value in range(1 << (1 << n)):
        table = format(value, f"0{1 << n}b")
        template = language.generate(table)
        assert template.source.count("$") == n
        for row, bits in enumerate(product((0, 1), repeat=n)):
            output = esolangs.run(NAME, language.instantiate(template, bits))
            dump = output.unwrap().output
            assert esolangs.read_answer(NAME, dump) == table[row]
            # The current queue ends on the answer, S's front.
            assert dump.endswith("\nPointer: 1"), (table, row)


@pytest.mark.medium
def test_the_tree_ends_on_the_answer() -> None:
    """Every row of every table n<=3 answers, the cursor in W_1, S's front."""
    for n in (1, 2, 3):
        for value in range(1 << (1 << n)):
            table = format(value, f"0{1 << n}b")
            tree = _tree(table).source
            for row, bits in enumerate(product(",.", repeat=n)):
                fill = iter(bits)
                dump = _dump("".join(next(fill) if c == "$" else c for c in tree))
                assert esolangs.read_answer(NAME, dump) == table[row], (table, row)
                assert dump.endswith("\nPointer: 1"), (table, row)


@pytest.mark.medium
@pytest.mark.parametrize("cap", [2, 7])
def test_the_chunks_answer_at_every_width(
    cap: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every row answers, with inputs ignored, at every item width raced.

    A cap of 7 counts the inputs into X and Y; a cap of 2 forks into chains.
    """
    monkeypatch.setattr(chunks, "_CAP", cap)
    raced = chunks.WIDTHS
    for ignored in [(), (0,), (7,), (1, 4)]:
        monkeypatch.setattr(chunks, "WIDTHS", raced)
        used = [i for i in range(8) if i not in ignored]
        inner = f"{random.Random(7).getrandbits(1 << len(used)):0{1 << len(used)}b}"
        table = "".join(
            inner[int("".join(f"{row:08b}"[i] for i in used), 2)] for row in range(256)
        )
        template = esolangs.Language(NAME).generate(table)
        assert template.source == chunks.chunk_dragon(table, 8).source
        assert ("[v,^.v.^.]" in template.source) == (cap == 7)
        for offset in raced:
            monkeypatch.setattr(chunks, "WIDTHS", (offset,))
            source = chunks.chunk_dragon(table, 8).source
            assert source.count("$") == 8
            for row, bits in enumerate(product(",.", repeat=8)):
                fill = iter(bits)
                code = "".join(next(fill) if c == "$" else c for c in source)
                dump = _dump(code)
                assert esolangs.read_answer(NAME, dump) == table[row]
                assert dump.endswith("\nPointer: 1")


@pytest.mark.medium
def test_a_swapped_node_answers_wrong() -> None:
    """Positive control: exchanging a node's branches flips its rows."""
    table = "01100110"
    tree = _tree(table).source
    broken = tree.replace("[,,v!^!!.],[,v^!.],", "[,,v^!!.],[,v!^!.],")
    assert broken != tree
    wrong = 0
    for row, bits in enumerate(product(",.", repeat=3)):
        answers = []
        for program in (tree, broken):
            fill = iter(bits)
            source = "".join(next(fill) if c == "$" else c for c in program)
            answers.append(esolangs.read_answer(NAME, _dump(source)))
        assert answers[0] == table[row]
        wrong += answers[1] != table[row]
    assert wrong


@pytest.mark.medium
def test_walks_answer_every_row() -> None:
    """Every table of three inputs, and longer ones; the control forgets a move."""
    rules: list[Callable[[int], object]] = [
        lambda row: row & row >> 1,
        lambda row: row % 5 == 0,
        lambda row: "0110" in f"{row:06b}",
    ]
    tables = [f"{value:08b}" for value in range(1, 255)]
    tables += ["".join(str(int(bool(f(row)))) for row in range(64)) for f in rules]
    caught = 0
    for table in tables:
        n = len(table).bit_length() - 1
        layout = walk_dragon(table, n)
        assert layout is not None
        for row, bits in enumerate(product((0, 1), repeat=n)):
            fill = iter(",."[bit] for bit in bits)
            source = "".join(next(fill) if c == "$" else c for c in layout.source)
            dump = _dump(source)
            assert esolangs.read_answer(NAME, dump) == table[row], (table, row)
            assert dump.endswith("\nPointer: 1"), (table, row)
            broken = source.replace("^[v[v,^^.v.^.v],", "^[v[v,^^.v^.v],", 1)
            assert broken != source
            caught += esolangs.read_answer(NAME, _dump(broken)) != table[row]
    assert caught > 500
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert len(esolangs.generate(NAME, adjacent).source) == 273


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    examples = [
        "!^[]",
        "!^[:]",
        "!v!^!.v!!\n[v,^,v!^,],",
        "!!v!^[:..[v,^.v!^..,]]",
        "!v!^!.v!!\n^[v,^.v!^.],",
        (Path(__file__).parents[1] / f"{NAME}.txt").read_text(),
    ]
    corpus = [*model.programs(205909, 1500, examples), *generated(NAME, 1, 60)]
    # Control: a copy whose ``:`` puts the queue back at the front.
    broken = broken_copy(
        model,
        "cur.c.append(x)\n            made",
        "cur.c.appendleft(x)\n            made",
    )
    kinds = match_model(NAME, model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100


def test_the_answer_reads_only_at_the_two_recorded_depths() -> None:
    """Both recorded halting depths read; a digit added to either does not."""
    assert esolangs.read_answer(NAME, "Queue: [[][]]\nPointer: 1") == "1"
    assert esolangs.read_answer(NAME, "Queue: [[][[]]]\nPointer: 0") == "1"
    assert esolangs.read_answer(NAME, "Queue: [[[]]]\nPointer: 1") == "0"
    for padded in ("Queue: [[][]]\nPointer: 10", "Queue: [[][]]\nPointer: 00"):
        with pytest.raises(esolangs.ProgramError, match="no answer this could read"):
            esolangs.read_answer(NAME, padded)
