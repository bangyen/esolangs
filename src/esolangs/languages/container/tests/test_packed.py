"""Signed-difference maxima and simultaneous admission by the default race."""

import pytest

from esolangs.languages.container.generator import (
    _packed_program,
    _threshold_program,
    block_bits,
    container,
)
from esolangs.languages.container.interpreter import _Machine
from esolangs.languages.container.proof_formulas import execution_terms
from esolangs.languages.container.tests.resource_witnesses import resource_tables
from esolangs.languages.container.tests.source_size import packed_max
from tests.support.event_io import ReadFirstIO, count_steps


def test_five_input_source_maximum() -> None:
    # Keep the largest threshold price per final two-bit word and packed price.
    weights = [16, 8, 4, 2, 1]
    fixed = len(_packed_program(5, weights, 1, iter([0]))) - 1
    base = len(_threshold_program(5, weights, "0" * 32))
    states: dict[tuple[int, int], int] = {}
    for h in range(16):
        following: dict[tuple[int, int], int] = {}
        for word in range(4):
            first, last = divmod(word, 2)
            inside = (6 + len(str(2 * h + 1)) + first) if first != last else 0
            if not h:
                following[word, fixed + 1] = base + inside
                continue
            for (prior, price), threshold in states.items():
                extra = len(f"\n{word - prior} b>={16 + h}") if word != prior else 0
                boundary = (
                    6 + len(str(2 * h)) + (1 - first) if prior % 2 != first else 0
                )
                key = word, price + extra
                following[key] = max(
                    following.get(key, 0), threshold + inside + boundary
                )
        states = following
    # 454 bounds the packed and threshold prices.  One word sequence reaches
    # it on both, and the tree ships it at 349, so 453 is the maximum.
    assert max(min(price, v) for (_, price), v in states.items()) == 454
    reaching = _priced_at_least(454, fixed + 1, base)
    assert reaching == ["11100100111001001110010011100100"]
    assert len(container(reaching[0])) == 349
    # Positive control: 4,589 sequences reach 453.
    assert len(_priced_at_least(453, fixed + 1, base)) == 4589
    # An ignored input leaves four essential ones: the packed route's eight
    # blocks take at most seven 9-character word changes.
    for at in range(5):
        lifted = [8, 4, 2, 1]
        lifted.insert(at, 0)
        fixed = len(_packed_program(5, lifted, 1, iter([0])))
        assert fixed + 7 * len("\n-3 b>=15") < 453


def _priced_at_least(target: int, packed: int, threshold: int) -> list[str]:
    """Five-input tables whose packed and threshold prices both reach target."""

    def inside(h: int, word: int) -> int:
        first, last = divmod(word, 2)
        return (6 + len(str(2 * h + 1)) + first) if first != last else 0

    def boundary(h: int, prior: int, word: int) -> int:
        first = word // 2
        return 6 + len(str(2 * h)) + (1 - first) if prior % 2 != first else 0

    def extra(h: int, prior: int, word: int) -> int:
        return len(f"\n{word - prior} b>={16 + h}") if word != prior else 0

    # The largest price each route can still add from block h after `prior`.
    more = {(16, word): (0, 0) for word in range(4)}
    for h in range(15, 0, -1):
        for prior in range(4):
            more[h, prior] = (
                max(extra(h, prior, w) + more[h + 1, w][0] for w in range(4)),
                max(
                    inside(h, w) + boundary(h, prior, w) + more[h + 1, w][1]
                    for w in range(4)
                ),
            )
    found: list[str] = []

    def walk(words: list[int], price: int, cost: int) -> None:
        h = len(words)
        if h == 16:
            found.append("".join(f"{word:02b}" for word in words))
            return
        for word in range(4):
            p = price + extra(h, words[-1], word)
            c = cost + inside(h, word) + boundary(h, words[-1], word)
            if min(p + more[h + 1, word][0], c + more[h + 1, word][1]) >= target:
                walk([*words, word], p, c)

    for word in range(4):
        walk([word], packed, threshold + inside(0, word))
    return found


def _letters(count: int) -> int:
    cost, width, available = 0, 1, 52
    while count > 0:
        take = min(count, available)
        cost += width * take
        count -= take
        width += 1
        available *= 52
    return cost


def test_competing_prices_at_the_finite_cutoffs() -> None:
    for n in range(19, 512):
        s = block_bits(n)
        size = 1 << s
        high = n - s
        blocks = 1 << high
        limit = (1 << size) - 1
        digits = len(str(limit))
        top = limit // 10 ** (digits - 1)
        nodes = blocks - 1 + 3 * (blocks - 2 * (top + 1) - 2)
        tree = 2 * nodes + 4 * _letters(nodes) + 2 * _letters(blocks - 3)
        threshold = sum(
            j * (1 << (j - 1)) * (6 + len(str(size << j))) for j in range(1, high)
        )
        cap = packed_max(n) if n < 32 else blocks * (digits + 7 + len(str(blocks)))
        assert min(tree, threshold) >= cap


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14])
def test_selected_witness_executes(n: int) -> None:
    (table,) = resource_tables(n)
    program = container(table)
    assert len(program) == (453 if n == 5 else packed_max(n))
    ticks = execution_terms(n, program)["E"]
    for row in (0, table.index("1"), len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(program.splitlines(), io)
        assert count_steps(machine, ticks) == ticks
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")


@pytest.mark.medium
@pytest.mark.parametrize("n", [9, 11, 12, 13, 15, 16, 17, 18])
def test_finite_witness_reaches_the_price(n: int) -> None:
    (table,) = resource_tables(n)
    assert len(container(table)) == packed_max(n)
