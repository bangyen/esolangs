"""Check the depth-five witness without expanding its full truth table."""

from collections import Counter
from itertools import product

from esolangs.languages.turing_code.proof_formulas import (
    _digits_through,
    _packed_cost,
    _partial_cost,
    size_and_inputs,
)
from esolangs.languages.turing_code.tests.resource_witnesses import (
    _five_level_word,
    _four_level_word,
    _offset_rank,
    _ranked_pair,
    _repeat_alphabet,
    _six_level_pair,
    _transition_rank,
)


def test_depth_five_competing_prices() -> None:
    wide = 65536 - 9998
    mixed = 2 * 1024 * wide
    late = wide * (wide - 1) + mixed
    assert 256**2 - 248 * 247 <= 8974
    assert 2**32 - late + 2 >= 10**9
    for n in range(43, 76):
        rows = 1 << n
        cells = rows // 64
        pairs = cells - 2**31
        available, _ = _repeat_alphabet(n, 5, late)
        first = min(pairs, available)
        loss = 2 * 65536 * 11102 + 2 * mixed * (-(-first // late))
        price = _packed_cost(n, 5)
        assert size_and_inputs(n) == (36 + 2 * n + price, n)
        assert min(3 * rows // 8, 6 * rows // 16 - loss - 2 * (pairs - first)) > price
        if pairs <= available:
            assert _digits_through(cells + 1) - 2 >= 10 * cells
            assert 32 * cells > price


def test_deeper_packing_stops() -> None:
    for depth, late, arities in (
        (4, 53325, range(37, 43)),
        (5, 55538 * 57585, range(70, 76)),
    ):
        prefix = 1 << (1 << depth)
        lower_count = sum(1 << (1 << d) for d in range(1, depth + 1))
        for n in arities:
            cells = 1 << (n - depth - 1)
            available, start = _repeat_alphabet(n, depth, late)
            k = prefix // 2 + available
            width = len(str(k + 1))
            deficit = width * k - (_digits_through(k + 1) - 2)
            assert 0 <= start < available
            assert len(str(2 + prefix // 2 + start)) == width
            suffix = available - start
            assert 0 < (cells - k) // 2 <= suffix * (suffix - 2)
            lower = (12 + 4 * width) * k + (width + 1) * cells - 3 * deficit
            assert lower > _packed_cost(n, depth)
            top = cells // 2
            following = (12 + 2 * len(str(top + 2))) * top + 2 * (
                _digits_through(top + 1) - 2
            )
            assert following > _partial_cost(cells, k, lower_count)


def test_scaled_offset_witness() -> None:
    bands = (2, 2, 4)
    ranks = [_ranked_pair(i, bands) for i in range(64)]
    assert set(ranks) == set(product(range(8), repeat=2))
    assert ranks[:8] == [(i, i) for i in range(8)]
    assert all(min(pair) >= 2 and max(pair) >= 4 for pair in ranks[-28:])
    tape = [_offset_rank(i, 16, 8, 48, 32) for i in range(128)]
    pairs = list(zip(tape[::2], tape[1::2], strict=True))
    assert len(set(pairs[:56])) == 56
    assert set(pairs[56:]) <= set(pairs[40:56])
    assert len(set(zip(pairs[::2], pairs[1::2], strict=True))) == 32


def test_five_level_word_boundaries() -> None:
    # The initial diagonals recursively duplicate each byte's halves.
    assert _five_level_word(43, 0) == b"0" * 32
    assert _five_level_word(43, 255) == b"1" * 32
    wide = 55538
    late = wide * (wide - 1) + 2048 * wide
    available, start = _repeat_alphabet(75, 5, late)
    pos = 2**32 + 2 * available
    for j in range(4):
        rank = _offset_rank(pos + j, 2**32, late, available, start)
        assert _five_level_word(75, pos + j) == _five_level_word(75, rank)


def test_depth_six_transition() -> None:
    n = 76
    narrow = 10**9 - 2
    wide = 2**32 - narrow
    count = 13169696378208920301
    mixed = count - wide**2 - narrow // 2
    price = _packed_cost(n, 5) - mixed
    assert mixed <= 9 * 10**8 * wide
    assert size_and_inputs(n) == (price + 36 + 2 * n, n)
    words = 1 << (n - 5)
    costly = 55538 * 55537
    assert costly <= wide <= costly + 2 * 2048 * 55538
    assert (
        min(
            11 * words + 2 * wide * costly - 7 * (narrow + mixed),
            12 * words - 4 * (narrow + mixed),
            52 * (words // 4),
        )
        > price
    )
    assert _digits_through(words // 4 + 1) - 2 >= 20 * (words // 4)
    assert (words // 2 - count) // 2 <= (count - 10**19) * (count - 10**19 - 2)
    assert _six_level_pair(narrow // 2 - 1) == (narrow - 2, narrow - 1)
    assert _six_level_pair(narrow // 2) == (narrow, narrow)
    assert _six_level_pair(narrow // 2 + wide) == (10**8 - 2, narrow)
    assert _six_level_pair(narrow // 2 + wide + mixed) == (narrow, narrow + 1)
    assert _six_level_pair(count - 1) == (2**32 - 1, 2**32 - 2)
    assert tuple(_transition_rank(2 * count + i) for i in range(2)) == _six_level_pair(
        10**19
    )


def test_wide_words_cover_decoder_halves() -> None:
    halves = Counter(_four_level_word(i)[:8] for i in range(9998, 65536))
    assert len(halves) == 256
    assert min(halves.values()) == 163
