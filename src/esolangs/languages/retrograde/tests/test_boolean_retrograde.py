"""Exhaustive Boolean contracts and an independent set-tape reference."""

from itertools import product
from random import Random

import esolangs
from esolangs import run as execute
from esolangs.languages.retrograde.generator import retrograde
from esolangs.runtime.io import ScriptedIO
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
    assert n3_source == 18147
    from esolangs.languages.retrograde.descriptor import PAIR
    from esolangs.languages.retrograde.generator import _tree

    # The bare tree's invariants, before the cleanup wraps it.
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
    _check_two_final_dumps()
    _check_routes()
    # Positive control: without the answer's toggle a one reads zero.
    source = esolangs.Language("Retrograde").instantiate(
        esolangs.generate("Retrograde", "01"), (1,)
    )
    assert source.source.count(">*<") == 1
    broken = source.source.replace(">*<", "><")
    output = execute("Retrograde", broken).unwrap().output
    assert esolangs.read_answer("Retrograde", output) == "0"


def _check_constants() -> None:
    from esolangs.languages.retrograde.interpreter import run

    for n, bit, _options, template in constant_artifacts("Retrograde", range(1, 13)):
        assert template.source.count("$") == n
        for bits in ([0] * n, [1] * n):
            source = esolangs.Language("Retrograde").instantiate(template, bits)
            pointer, direction, tape = _reference(source.source.replace("\n", ""))
            # Cleaned up: every input cell and the answer cell 1, the copy past it.
            assert (pointer, direction) == (n + 1, 1)
            assert tape == {*range(n + 1), *(n + 1,) * (bit == "1")}
            io = ScriptedIO("7")
            run(source.source, io)
            assert esolangs.read_answer("Retrograde", io.getvalue()) == bit
            assert io.reads == 0
            assert io.input_char() == ord("7")


def _check_two_final_dumps() -> None:
    """Every row of a program ends in one dump an answer; the bare tree does not."""
    language = esolangs.Language("Retrograde")
    for n in (1, 2, 3):
        for value in range(2 ** (1 << n)):
            table = format(value, f"0{1 << n}b")
            template = esolangs.generate("Retrograde", table)
            dumps = {
                execute("Retrograde", language.instantiate(template, bits).source)
                .unwrap()
                .output
                for bits in product((0, 1), repeat=n)
            }
            assert len(dumps) == len(set(table)), (table, dumps)
            # The dump is the answer's: n + 1 ones then the bracketed answer.
            assert dumps == {
                f"Tape: {'1 ' * (n + 1)}[{bit}]\nDirection: forward" for bit in table
            }
    # Positive control: the tree alone leaves its inputs on the tape.
    from esolangs.languages.retrograde.descriptor import PAIR
    from esolangs.languages.retrograde.generator import _tree

    tree = _tree("0110")
    dumps = set()
    for bits in product((0, 1), repeat=2):
        filled = list(tree.source)
        for (start, end), bit in zip(tree.spans, bits, strict=True):
            filled[start:end] = PAIR[bit]
        dumps.add(execute("Retrograde", "".join(filled)).unwrap().output)
    assert len(dumps) == 4


def _check_routes() -> None:
    """Every route at every split: each row right, one dump an answer.

    Positive control: the lookup without its cleanup leaves its inputs and its
    folded block on the tape, so its dumps are more than two.
    """
    from esolangs.generation.projection import input_weights, signed_sums
    from esolangs.generation.template import TemplateLayout, layout_fragments
    from esolangs.languages.retrograde import generator as gen
    from esolangs.languages.retrograde.descriptor import PAIR

    def dumps(template: TemplateLayout, table: str, *, check: bool = True) -> set[str]:
        n = len(table).bit_length() - 1
        out = set()
        for row, bits in enumerate(product((0, 1), repeat=n)):
            filled = list(template.source)
            for (start, end), bit in zip(template.spans, bits, strict=True):
                filled[start:end] = PAIR[bit]
            output = execute("Retrograde", "".join(filled)).unwrap().output
            if check:
                assert esolangs.read_answer("Retrograde", output) == table[row]
            out.add(output)
        return out

    for n in (2, 4, 5):
        rng = Random(77 * n)
        tables = ["".join(rng.choice("01") for _ in range(1 << n)) for _ in range(3)]
        tables.append("".join("01"[r.bit_count() * 2 > n] for r in range(1 << n)))
        # An ignored input, the second.
        tables.append("".join(tables[0][r >> 1 & ~1 | r & 1] for r in range(1 << n)))
        for table in tables:
            routes = [
                gen._cleaned(gen._lookup_parts(table, m), n, west=True)
                for m in range(n + 1)
            ]
            routes += [
                gen._cleaned(gen._counted_parts(n, summed), n + 1)
                for summed in signed_sums(input_weights(table, n))
            ]
            for route in routes:
                assert len(dumps(route, table)) == len(set(table)), table
    parts = gen._lookup_parts("0110", 1)
    bare = layout_fragments(parts)
    assert len(dumps(bare, "0110", check=False)) > 2
