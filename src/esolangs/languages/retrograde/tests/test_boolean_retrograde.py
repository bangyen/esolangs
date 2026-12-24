"""Exhaustive Boolean contracts and an independent set-tape reference."""

from itertools import product
from operator import and_
from random import Random
from unittest.mock import patch

import esolangs
from esolangs import run as execute
from esolangs.languages.retrograde.generator import retrograde
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    assert_halves_in_step,
    constant_artifacts,
    evaluate_generated,
)


def _reference(code: str) -> tuple[int, int, set[int]]:
    stack = []
    pairs = {}
    for i, c in enumerate(code):
        if c == "{":
            stack.append(i)
        elif c == "}":
            j = stack.pop()
            pairs[i], pairs[j] = j, i
    cursor = pointer = 0
    direction = 1
    tape: set[int] = set()
    for _ in range(10_000):
        if not 0 <= cursor < len(code):
            return pointer, direction, tape
        c = code[cursor]
        if c in "*<>/\\":
            if c == ">":
                pointer += direction
            elif c == "<":
                pointer -= direction
            elif (
                c == "*"
                or (c == "/" and direction > 0)
                or (c == "\\" and direction < 0)
            ):
                tape.symmetric_difference_update((pointer,))
        elif pointer in tape:
            cursor = pairs[cursor]
            direction *= -1
        cursor += direction
    raise AssertionError("reference step cap")


def check_boolean_tables() -> None:
    _check_constants()
    _check_shared_route()
    assert retrograde("0110") == esolangs.generate("Retrograde", "0110").source
    n3_source = 0
    for n in (1, 2, 3):
        for value in range(2 ** (1 << n)):
            table = format(value, f"0{1 << n}b")
            assert evaluate_generated("Retrograde", table) == table
            if n == 3:
                n3_source += len(esolangs.generate("Retrograde", table).source)
    # 12,399 before the stored lookup, 11,943 before the complement route,
    # 11,599 before the left answer cell, 11,411 before two halves in turn.
    assert n3_source == 11249
    from esolangs.languages.retrograde.descriptor import PAIR
    from esolangs.languages.retrograde.generator import _layout

    # The tree route's invariants; the stored lookup undercuts it here.
    for n in (4, 5, 6):
        rng = Random(1000 * n)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        tree = _layout(table)
        for row, bits in enumerate(product((0, 1), repeat=n)):
            filled = list(tree.source)
            for (start, end), bit in zip(tree.spans, bits, strict=True):
                filled[start:end] = PAIR[bit]
            source = "".join(filled)
            pointer, direction, tape = _reference(source)
            assert (pointer, direction) == (n, 1)
            assert tuple(int(i in tape) for i in range(n)) == bits
            expected = str(int(pointer in tape))
            assert (
                execute("Retrograde", source).unwrap().output == expected == table[row]
            )
    source = esolangs.Language("Retrograde").instantiate(
        esolangs.generate("Retrograde", "01"), (0,)
    )
    at = source.source.index("/")
    broken = source.source[:at] + "\\" + source.source[at + 1 :]
    assert (
        execute("Retrograde", broken, limits=esolangs.ExecutionLimits(max_steps=1000))
        .unwrap()
        .output
        != "0"
    )


def _check_constants() -> None:
    assert_analysis_complement("Retrograde", "subtree_ids")
    from esolangs.languages.retrograde.interpreter import run

    for n, bit, _options, template in constant_artifacts("Retrograde", range(1, 13)):
        assert template.source.count("$") == n
        for bits in ([0] * n, [1] * n):
            source = esolangs.Language("Retrograde").instantiate(template, bits)
            pointer, direction, tape = _reference(source.source.replace("\n", ""))
            assert (pointer, direction) == (n, 1)
            assert [int(i in tape) for i in range(n)] == bits
            io = ScriptedIO("7")
            run(source.source, io)
            assert io.getvalue() == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


def _check_shared_route() -> None:
    """The shared route answers, its bounds are exact, and each leaf counts."""
    from esolangs.languages.retrograde import generator
    from esolangs.languages.retrograde.shared import shared_bounds, shared_retrograde
    from tests.proofs.measurement import measure
    from tests.support.witness_tables import narrow_automaton

    language = esolangs.Language("Retrograde")
    # Two halves run one after the other are shorter than the shared route here.
    with patch.object(generator, "_split", return_value=[]):
        # Below n=9 the stored lookup is shorter than the shared route; no two
        # inputs of this automaton interchange (mod3_narrow's fall in two classes).
        for table in (narrow_automaton(9, 4, 4),):
            layout = shared_retrograde(table)
            assert layout is not None
            assert esolangs.generate("Retrograde", table).source == layout.source
            assert evaluate_generated("Retrograde", table) == table
        assert shared_bounds(layout.source) == measure(
            "Retrograde", table, written=True
        )
        wide = narrow_automaton(16, 4, 1)
        assert len(esolangs.generate("Retrograde", wide).source) == 1443
    # Positive control: the last toggle (the answer's) removed, ones read zero.
    at = layout.source.rindex("*}")
    cut = layout.source[:at] + layout.source[at + 1 :]
    template = esolangs.generate("Retrograde", table)
    answers = ""
    for bits in product((0, 1), repeat=9):
        source = language.instantiate(template, bits).source
        fill = iter(source[i] for i, c in enumerate(template.source) if c == "$")
        mutant = "".join(next(fill) if c == "$" else c for c in cut)
        answers += execute("Retrograde", mutant).unwrap().output
    assert answers != table


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Retrograde", 422, and_)
