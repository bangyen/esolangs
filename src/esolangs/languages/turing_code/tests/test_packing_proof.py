"""Check the uniform witness against both cuts and the emitted depth race."""

from collections import Counter

import pytest

from esolangs.languages.turing_code.generator import _bit_reversed, _Blocks, _program
from esolangs.languages.turing_code.proof_formulas import (
    _body,
    _packed_cost,
    full_depth,
    size_and_inputs,
)
from esolangs.languages.turing_code.tests.resource_witnesses import _balanced


@pytest.mark.medium
def test_uniform_witness_prices_every_visited_depth() -> None:
    for m in range(1, 15):
        blocks = _Blocks()
        cells = list(map(int, _balanced(m)))
        previous = 0
        for depth in range(full_depth(m) + 2):
            tape = _bit_reversed(cells, m - depth)
            text, rules, encounter_size = _program(blocks, tape, depth, skips=False)
            size = len(text) + len(rules)
            assert encounter_size == size
            if depth > full_depth(m):
                assert size > previous
                assert len(set(tape)) == len(tape)
                if m >= 3:
                    children = Counter(c for b in tape for c in blocks.halves[b])
                    assert len(children) == 1 << (1 << (depth - 1))
                    assert len(set(children.values())) == 1
                break
            assert len(set(tape)) == 1 << (1 << depth)
            assert len(set(Counter(tape).values())) == 1
            assert size == _packed_cost(m, depth)
            previous = size
            half = len(cells) // 2
            cells = [
                blocks.join(a, b)
                for a, b in zip(cells[:half], cells[half:], strict=True)
            ]


def test_one_skipped_input_dominates_the_other_projections() -> None:
    for n in range(1, 80):
        assert size_and_inputs(n) == max(
            (36 + 2 * n + 2 * (n - m) + 51 * (m < n) + _body(m), m)
            for m in range(1, n + 1)
        )
    # Straddle the arrival of a complete dictionary far beyond materializable tapes.
    for n in (4119, 4120, 8192 + 12, 8192 + 13, 8192 + 14):
        assert _body(n) >= _body(n - 1) + 2


def test_late_frequent_block_gets_a_one_digit_name() -> None:
    blocks = _Blocks()
    pairs = [blocks.join(a, b) for a in (0, 1) for b in (0, 1)]
    alphabet = [blocks.join(a, b) for a in pairs for b in pairs]
    cells = alphabet + [alphabet[-1]] * 16
    text, rules, encounter_size = _program(blocks, cells, 2, skips=False)
    names = [int(name) for name in text.rstrip(",").split(",")]
    assert names[-1] == names[15] == 2
    assert encounter_size - len(text) - len(rules) == 16
