"""Exhaustive Boolean contracts and an independent set-tape reference."""

from itertools import product
from random import Random

import esolangs
from esolangs import run as execute
from esolangs.languages.retrograde.generator import retrograde
from esolangs.runtime.io import ScriptedIO
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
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


def _tested(table: str, bits: tuple[int, ...]) -> set[int]:
    """Return the inputs the tree tests on the row ``bits``: halves that differ."""
    tested: set[int] = set()
    start = 0
    for depth, bit in enumerate(bits):
        size = len(table) >> depth
        span = table[start : start + size]
        if size == 1 or len(set(span)) == 1:
            break
        if span[: size // 2] != span[size // 2 :]:
            tested.add(depth)
            start += size // 2 * bit
        else:
            # Equal arms: the code runs the one-arm whatever the bit.
            start += size // 2
    return tested


def check_boolean_tables() -> None:
    _check_constants()
    assert retrograde("0110") == esolangs.generate("Retrograde", "0110").source
    n3_source = 0
    for n in (1, 2, 3):
        for value in range(2 ** (1 << n)):
            table = format(value, f"0{1 << n}b")
            assert evaluate_generated("Retrograde", table) == table
            if n == 3:
                n3_source += len(esolangs.generate("Retrograde", table).source)
    assert n3_source == 10735
    from esolangs.languages.retrograde.descriptor import PAIR
    from esolangs.languages.retrograde.generator import _tree

    # The tree route's invariants; the stored lookup undercuts it here.
    for n in (4, 5, 6):
        rng = Random(1000 * n)
        table = "".join(rng.choice("01") for _ in range(1 << n))
        tree = _tree(table)
        for row, bits in enumerate(product((0, 1), repeat=n)):
            filled = list(tree.source)
            for (start, end), bit in zip(tree.spans, bits, strict=True):
                filled[start:end] = PAIR[bit]
            source = "".join(filled)
            pointer, direction, tape = _reference(source)
            assert (pointer, direction) == (n, 1)
            # Each input the row's path tests, once at its depth, ends complemented;
            # an untested one, ignored or past a constant span, keeps its bit.
            assert tuple(int(i in tape) for i in range(n)) == tuple(
                bit ^ (i in _tested(table, bits)) for i, bit in enumerate(bits)
            )
            expected = str(int(pointer in tape))
            output = execute("Retrograde", source).unwrap().output
            assert esolangs.read_answer("Retrograde", output) == expected == table[row]
    # Positive control: without the answer's toggle a one reads zero.
    source = esolangs.Language("Retrograde").instantiate(
        esolangs.generate("Retrograde", "01"), (1,)
    )
    assert source.source.count(">*<") == 1
    broken = source.source.replace(">*<", "><")
    output = execute("Retrograde", broken).unwrap().output
    assert esolangs.read_answer("Retrograde", output) == "0"


def _check_constants() -> None:
    dense = format(Random(3).getrandbits(64), "064b")
    assert_analysis_complement("Retrograde", "read_at", dense)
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
            assert esolangs.read_answer("Retrograde", io.getvalue()) == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")
