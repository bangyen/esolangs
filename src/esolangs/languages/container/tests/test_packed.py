"""Signed-difference maxima and simultaneous admission by the default race."""

import pytest

from esolangs.languages.container.generator import (
    _packed_program,
    _threshold_program,
    container,
)
from esolangs.languages.container.interpreter import _Machine
from esolangs.languages.container.tests.resource_witnesses import resource_tables
from tests.support.event_io import ReadFirstIO, count_steps


def test_five_input_source_maximum() -> None:
    # Keep the largest threshold price per final two-bit word and packed price.
    weights = [16, 8, 4, 2, 1]
    fixed = len(_packed_program(5, weights, 1, iter([1])))
    base = len(_threshold_program(5, weights, "0" * 32))
    states: dict[tuple[int, int], int] = {}
    for h in range(16):
        following: dict[tuple[int, int], int] = {}
        for word in range(4):
            first, last = divmod(word, 2)
            inside = (6 + len(str(2 * h + 1)) + first) if first != last else 0
            if not h:
                # A zero word is not written.
                following[word, fixed - 2 * (not word)] = base + inside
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
    # 425 bounds the packed and threshold prices.  One word sequence reaches
    # it on both, and it ships as a state walk at 237, so 424 is the maximum.
    assert max(min(price, v) for (_, price), v in states.items()) == 425
    reaching = _priced_at_least(425, fixed, base)
    assert reaching == ["11100100111001001110010011100100"]
    assert len(container(reaching[0])) == 237
    # Positive control: 4,573 sequences reach 424.
    assert len(_priced_at_least(424, fixed, base)) == 4573
    # An ignored input leaves four essential ones: the packed route's eight
    # blocks take at most seven 9-character word changes.
    for at in range(5):
        lifted = [8, 4, 2, 1]
        lifted.insert(at, 0)
        fixed = len(_packed_program(5, lifted, 1, iter([0])))
        assert fixed + 7 * len("\n-3 b>=15") < 424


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
        walk([word], packed - 2 * (not word), threshold + inside(0, word))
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


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14])
def test_selected_witness_executes(n: int) -> None:
    (table,) = resource_tables(n)
    program = container(table)
    for row in (0, table.index("1"), len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(program.splitlines(), io)
        count_steps(machine, 10_000_000)
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")
