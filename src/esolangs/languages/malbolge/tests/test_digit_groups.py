"""The premises of the digit build: its folds, its digits and its pointer cells."""

from __future__ import annotations

from itertools import product

import pytest

from esolangs.languages.malbolge.generator import digits, pointers
from esolangs.languages.malbolge.generator.emitter import _Jump, _Pieces
from esolangs.languages.malbolge.generator.isa import _ACTIVE, _ALL2, _char_for, _rot
from esolangs.languages.malbolge.interpreter import _crazy

_DIGIT = digits._DIGIT


def _word(trits: tuple[int, ...]) -> int:
    return sum(trit * 3**k for k, trit in enumerate(trits))


def _fold_words(s: tuple[int, ...], choice: digits._Choice) -> tuple[int, ...] | None:
    """Fold one group into ``S`` as whole words, a digit standing for its trit."""
    u = [*(uv[0] for uv in choice), *[1] * 6]
    v = [*(uv[1] for uv in choice), *[2] * 6]
    ends = []
    for digit, low_u, low_v in product(range(3), repeat=3):
        start = _word(tuple(digit if x == _DIGIT else x for x in s))
        first = _rot(_crazy(_word((low_v, *v)), start))
        ends.append(_rot(_crazy(first, _word((low_u, *u)))))
    # Alive: every digit, u and v keeps its own readout.
    if len(set(ends)) < (27 if _DIGIT in s else 9):
        return None
    trits = [{end // 3**k % 3 for end in ends} for k in range(10)]
    return tuple(next(iter(t)) if len(t) == 1 else _DIGIT for t in trits)


def test_the_fold_rule_matches_the_words() -> None:
    """Trit rule against word arithmetic, on every state three groups reach."""
    options = list(product(*(digits._preimages(r) for r in digits._READ_TRITS)))
    states = {(1,) * 10}
    refused = kept = 0
    for _ in range(2):
        following = set()
        for s, choice in product(sorted(states), options):
            rule = digits._fold(s, choice, "")
            words = _fold_words(s, choice)
            if rule is None:
                refused += words is None
                continue
            assert rule == words, (s, choice)
            kept += 1
            following.add(rule)
        states = following
    assert refused
    assert kept


@pytest.mark.medium
def test_readouts_are_the_product_of_their_digits() -> None:
    """The top digit is never 0, whose cells the code takes; no readout is all 2s."""
    readouts = set(digits._readouts())
    assert len(readouts) == 8**5
    seen = [{readout // 9**k % 9 for readout in readouts} for k in range(5)]
    assert [len(digit) for digit in seen] == [8] * 5
    assert 0 not in seen[4]
    assert 8 not in seen[1]


@pytest.mark.medium
def test_a_trit_0_of_2_merges_two_reads() -> None:
    """Positive control for the values' trit 0: a 2 there collides two readouts."""
    cells = next(digits._allocate(("", "", "")))
    for group in range(3):
        assert len(set(digits._known_words(cells, group).values())) == 8
        cell = cells.gadget[group][group]
        word = cells.known[cell]
        broken = cells._replace(known=cells.known | {cell: word - word % 3 + 2})
        assert len(set(digits._known_words(broken, group).values())) < 8, group


def test_every_address_can_name_every_answer() -> None:
    """Follow the source characters: each ends at its answer's sink in time."""
    to, answer, jumps = pointers._pointers()
    for cell, target in to.items():
        assert target - 1 in {_char_for(op, cell) for op in _ACTIVE}
    longest = 0
    for address, (label, sink) in product(range(94), pointers._SINKS.items()):
        character = pointers._table_char(address, label)
        assert character in {_char_for(op, address) for op in _ACTIVE}
        path = [character + 1]
        for _ in range(jumps):
            path.append(to[path[-1]])
        assert path[-1] == sink, (address, label)
        longest = max(longest, path.index(sink))
    assert longest <= jumps
    assert set(answer.values()) == set(pointers._SINKS)


def test_the_answer_cells_print_their_answers() -> None:
    """``p`` with ``A`` all-2 over each word, the last two written from the input."""
    words = digits._ANSWER_WORDS
    cells = next(digits._allocate(("", "", "")))
    copy, negate = cells.known[cells.copy], cells.known[cells.negate]
    for read in (48, 49):
        clean = _crazy(_crazy(read, copy), words["01"])
        doubled = _crazy(_ALL2, clean)
        negated = _crazy(_crazy(doubled, negate), words["10"])
        printed = [
            _crazy(_ALL2, word) % 256
            for word in (words["00"], words["11"], doubled, negated)
        ]
        assert printed == [48, 49, read, 97 - read]


@pytest.mark.medium
@pytest.mark.parametrize(("n", "pieces"), [(10, 2), (14, 3)])
def test_the_code_runs_around_the_table(n: int, pieces: int) -> None:
    """The code fills the free blocks and shares no cell with the table."""
    build = digits._digits(n)
    assert not set(build.code) & set(build.tables)
    gaps = digits._gaps(build.tables)
    used = [gap for gap in gaps if any(gap[0] <= cell < gap[1] for cell in build.code)]
    assert used == gaps[:pieces]
    # Every piece but the last ends on the jump out of it.
    for _, end in used[:-1]:
        last = max(cell for cell in build.code if cell < end)
        assert build.code[last] == _char_for("i", last)


def test_a_piece_too_short_to_leave_has_no_program() -> None:
    """A jump that never fits ends in a refusal, not a wrong program or a loop."""
    jump = _Jump(cell=2, turns=1, end=900)
    main = _Pieces(0, 0, [40, 41, 42, 1, 1], 1, [jump])
    for _ in range(3):
        main.step("*", 3)
    assert not main.close()
