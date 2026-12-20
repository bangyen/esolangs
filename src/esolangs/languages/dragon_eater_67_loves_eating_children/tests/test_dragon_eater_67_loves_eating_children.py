"""Tests for the !dragon!eater!67!loves!eating!children! interpreter and generator."""

import random
from itertools import product

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.generation.two_counters import TOP_LEVEL
from esolangs.languages.dragon_eater_67_loves_eating_children import chunks, generator
from esolangs.languages.dragon_eater_67_loves_eating_children.interpreter import (
    _Machine,
    run,
)
from esolangs.runtime.io import ScriptedIO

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
    assert _dump("") == "[]"
    assert _dump("!!") == "[[][]]"


def test_descend_ascend_and_rotate() -> None:
    assert _dump("!v!^") == "[[[]]]"
    assert _dump("!v!^!.") == "[[][[]]]"
    assert _dump("!v!^!,") == "[[]]"


def test_swap_enqueues_the_second_queue_first() -> None:
    assert _dump("!v!^!;") == "[[][[]]]"


def test_duplicate_enqueues_independent_copies() -> None:
    assert _dump("!v!^:") == "[[[]][[]]]"
    # Growing the first copy leaves the second as it was.
    assert _dump("!v!^:v!^") == "[[[][]][[]]]"


def test_bracket_loops_while_the_front_is_non_empty() -> None:
    assert _dump("!![,]") == "[[][]]"
    assert _dump("!v!^![,]") == "[[]]"


def test_moving_above_the_start_queue_dumps_its_parent() -> None:
    assert _dump("^!") == "[[][]]"
    assert _dump("!^") == "[[[]]]"


def test_unknown_commands_take_no_step() -> None:
    assert _dump("! \n!") == "[[][]]"
    io = ScriptedIO()
    machine = _Machine("x!y z!w", io)
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert io.getvalue() == "[[][]]"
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
            assert esolangs.read_answer(NAME, output.unwrap().output) == table[row]


@pytest.mark.medium
@pytest.mark.parametrize("cap", [2, 7])
@pytest.mark.parametrize("ignored", [(), (0,), (7,), (1, 4)])
def test_the_chunks_answer_at_every_width(
    ignored: tuple[int, ...], cap: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every row answers, with inputs ignored; a cap of 2 forks into chains."""
    monkeypatch.setattr(chunks, "_CAP", cap)
    used = [i for i in range(8) if i not in ignored]
    inner = f"{random.Random(7).getrandbits(1 << len(used)):0{1 << len(used)}b}"
    table = "".join(
        inner[int("".join(f"{row:08b}"[i] for i in used), 2)] for row in range(256)
    )
    template = esolangs.Language(NAME).generate(table)
    assert template.source == chunks.chunk_dragon(table, 8).source
    for row, bits in enumerate(product((0, 1), repeat=8)):
        assert str(template.evaluate(bits).answer) == table[row]


def test_item_changes_stay_under_their_price() -> None:
    """No run of chunks costs an item more than 4 a chunk and 2 over a chain.

    Relaxes over every reachable vector of costs by level, less 4 a chunk.
    """
    start = ((0, 0),)
    dearest = {start: 0}
    changed = {start}
    while changed:
        before, changed = changed, set()
        for vector in before:
            for residue in range(4):
                costs = [
                    (
                        level,
                        min(
                            cost + abs(level - last) + 2 * (level != last)
                            for last, cost in vector
                        ),
                    )
                    for level in range(residue, TOP_LEVEL + 1, 4)
                ]
                low = min(cost for _, cost in costs)
                after = tuple((level, cost - low) for level, cost in costs)
                total = dearest[vector] + low - 4
                if total > dearest.get(after, total - 1):
                    dearest[after] = total
                    changed.add(after)
    assert max(dearest.values()) <= 2


@pytest.mark.medium
def test_a_swapped_node_answers_wrong() -> None:
    """Positive control: exchanging a node's branches flips its rows."""
    language = esolangs.Language(NAME)
    template = language.generate("01100110")
    broken = template.source.replace("[,,v[,,!],^!!.],[,!.],", "[,,!!.],[,v[,,!],^!.],")
    assert broken != template.source
    wrong = 0
    for bits in product((0, 1), repeat=3):
        source = language.instantiate(template, bits).source
        fill = iter(source[i] for i, c in enumerate(template.source) if c == "$")
        mutant = "".join(next(fill) if c == "$" else c for c in broken)
        expected = esolangs.read_answer(NAME, _dump(source))
        wrong += esolangs.read_answer(NAME, _dump(mutant)) != expected
    assert wrong
    _check_shared_route()


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each body counts."""
    from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
        shared_bounds,
        shared_dragon,
    )
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import mod3_narrow

    language = esolangs.Language(NAME)
    # The chunk lookup beats the shared route here; check the shared one.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(generator, "CHUNKED_FROM", 99)
        for table in (mod3_narrow(6), mod3_narrow(7)):
            template = language.generate(table)
            layout = shared_dragon(table)
            assert layout is not None
            assert template.source == layout.source
            n = len(table).bit_length() - 1
            for row, bits in enumerate(product((0, 1), repeat=n)):
                output = esolangs.run(NAME, language.instantiate(template, bits))
                assert esolangs.read_answer(NAME, output.unwrap().output) == table[row]
        assert shared_bounds(template.source) == measure(NAME, table, written=True)
    assert len(language.generate(mod3_narrow(16)).source) == 2041
    # Positive control: the last level's 1 bodies build a zero's queue instead.
    cut = template.source[: template.source.rindex("!.v")]
    tail = template.source[len(cut) :].replace("[,!^!..v]", "[,!^!.v!v!^^.v]")
    answers = ""
    for bits in product((0, 1), repeat=7):
        source = cut + tail
        for bit in bits:
            source = source.replace("$", ",."[bit], 1)
        answers += esolangs.read_answer(NAME, _dump(source))
    assert answers != table


@pytest.mark.medium
def test_chunk_lookup_bounds_are_its_exact_worst() -> None:
    """X and W follow the chunk lookup, not the tree (215 steps, 1,132 bits)."""
    from esolangs.languages.dragon_eater_67_loves_eating_children import (
        proof_formulas,
    )
    from tests.proofs.measurement import measure

    table = f"{random.Random(1847).getrandbits(128):0128b}"
    source = esolangs.Language(NAME).generate(table).source
    exact = proof_formulas._shared(7, source)
    assert exact == (474, 1114) == measure(NAME, table, written=True)
