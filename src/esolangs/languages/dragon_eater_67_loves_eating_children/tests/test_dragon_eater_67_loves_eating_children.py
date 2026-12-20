"""Tests for the !dragon!eater!67!loves!eating!children! interpreter and generator."""

import random
from itertools import product

import pytest

import esolangs
from esolangs.exceptions import HaltError
from esolangs.languages.dragon_eater_67_loves_eating_children import generator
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
@pytest.mark.parametrize(
    ("used", "small"),
    [
        ((1,), "01"),
        ((0, 3), "0111"),
        ((1, 2, 4), "01101011"),
        ((0, 1, 2, 3), "0110100110010111"),
    ],
)
def test_the_chunks_answer_at_every_width(
    used: tuple[int, ...], small: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both polarities hold the table, with inputs ignored around the reads."""
    n = max(4, used[-1] + 2)
    table = "".join(
        small[int("".join(f"{row:0{n}b}"[i] for i in used), 2)] for row in range(1 << n)
    )
    language = esolangs.Language(NAME)
    for first, inverted in product(used, (False, True)):
        layout = generator._chunked(table, n - first, inverted=inverted)
        monkeypatch.setattr(generator, "_layout", lambda _t, chosen=layout: chosen)
        template = language.generate(table)
        for row, bits in enumerate(product((0, 1), repeat=n)):
            assert str(template.evaluate(bits).answer) == table[row]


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
    # The chunked tree now beats the shared route here; check the shared one.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            f"{generator.__name__}._chunked", lambda t, _b, **_: generator._tree(t)
        )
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


@pytest.mark.slow
def test_chunked_tree_bounds_are_its_exact_worst() -> None:
    """At n=11 the chunked tree ships; X and W follow it, not the tree.

    The tree formulas give 343 steps and 1,776 bits here; every row run
    (2026-12-19) peaks at 915 steps (row 647) and 6,862 bits.
    """
    from esolangs.languages.dragon_eater_67_loves_eating_children import (
        proof_formulas,
    )
    from esolangs.vm import make_vm
    from tests.proofs.deep.execution import run_to_answer
    from tests.support.witness_tables import row_bits

    n, name = 11, "!dragon!eater!67!loves!eating!children!"
    table = format(random.Random(1847).getrandbits(1 << n), f"0{1 << n}b")
    program = esolangs.generate(name, table)
    source = str(program.source)
    assert proof_formulas.execution_terms(n, source)["X"] == 915
    assert proof_formulas.workspace_terms(n, source)["W"] == 6862
    instance = esolangs.Language(name).instantiate(program, row_bits(647, n))
    assert run_to_answer(make_vm(name, instance, stdin="")) == 915
