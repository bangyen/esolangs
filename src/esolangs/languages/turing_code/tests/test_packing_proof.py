"""Check packed witnesses without expanding their full truth tables."""

from collections import Counter
from itertools import product

from esolangs.languages.turing_code.proof_formulas import (
    _digits,
    _digits_through,
    _packed_cost,
    _pair_peak,
    _pair_thresholds,
    _partial_cost,
    full_depth,
    packing_interval,
    size_and_inputs,
    three_depth_plan,
    transition_plan,
    uniform_packing,
)
from esolangs.languages.turing_code.tests.resource_witnesses import (
    _band_word,
    _five_level_word,
    _four_level_word,
    _offset_rank,
    _ranked_pair,
    _repeat_alphabet,
    _six_level_word,
    _three_depth_mask,
    _three_depth_pair,
    _transition_pair,
    _transition_rank,
    _uniform_word,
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
        (6, 2**64 - (10**19 - 2), range(133, 139)),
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
            if full_depth(n) > depth:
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
    assert _transition_pair(narrow // 2 - 1, narrow, wide, count) == (
        narrow - 2,
        narrow - 1,
    )
    assert _transition_pair(narrow // 2, narrow, wide, count) == (narrow, narrow)
    assert _transition_pair(narrow // 2 + wide, narrow, wide, count) == (
        10**8 - 2,
        narrow,
    )
    assert _transition_pair(narrow // 2 + wide + mixed, narrow, wide, count) == (
        narrow,
        narrow + 1,
    )
    assert _transition_pair(count - 1, narrow, wide, count) == (2**32 - 1, 2**32 - 2)
    assert tuple(
        _transition_rank(2 * count + i, 2**32, count) for i in range(2)
    ) == _transition_pair(10**19, narrow, wide, count)


def test_wide_words_cover_decoder_halves() -> None:
    halves = Counter(_four_level_word(i)[:8] for i in range(9998, 65536))
    assert len(halves) == 256
    assert min(halves.values()) == 163


def test_complete_sixth_dictionary() -> None:
    late = 2**64 - (10**19 - 2)
    wide = 2**32 - (10**9 - 2)
    assert late < wide * (wide - 1)
    missing = 2 * 2**32 * sum(10**j - 2 for j in range(1, 10))
    for n in range(77, 139):
        rows = 1 << n
        price = _packed_cost(n, 6)
        assert size_and_inputs(n) == (36 + 2 * n + price, n)
        assert min(11 * rows // 32 - missing, 3 * rows // 8) > price
        cells = rows // 128
        available, _ = _repeat_alphabet(n, 6, late)
        if cells - 2**63 <= available:
            assert full_depth(n) == 6
            assert (12 + 2 * len(str(cells + 2))) * cells + 2 * (
                _digits_through(cells + 1) - 2
            ) > price


def test_depth_seven_crossings() -> None:
    alphabet = 2**64
    narrow = 10**19 - 2
    medium = 9 * 10**18
    wide = alphabet - narrow
    lower_count = sum(1 << (1 << d) for d in range(1, 7))
    for n in (139, 140, 141):
        rows = 1 << n
        words = rows // 64
        price, count = _pair_peak(n, 6)
        extra = count - wide**2 - narrow // 2
        mixed = min(extra, 2 * wide * medium)
        both_medium = extra - mixed
        assert 0 <= both_medium <= medium * (medium - 2)
        assert _packed_cost(n, 6) - mixed - 2 * both_medium == price
        assert size_and_inputs(n) == (price + 36 + 2 * n, n)
        short_uses = narrow + mixed + 2 * both_medium
        assert (
            min(
                22 * words - 18 * short_uses,
                22 * words - 14 * short_uses,
                24 * words - 8 * short_uses,
            )
            > price
        )
        deep = _partial_cost(words // 2, count, lower_count)
        assert _partial_cost(words // 2, count - 1, lower_count) <= price <= deep
        assert len(str(count + 2)) == len(str(count + lower_count + 2))
        start = max(10 ** (len(str(count + 1)) - 1), count - wide * (wide - 1))
        suffix = count - start
        assert (words // 2 - count) // 2 <= suffix * (suffix - 2)
        top = words // 4
        assert 12 * top + 2 * (_digits_through(top + 1) - 2) > deep
        assert _transition_pair(count - 1, narrow, wide, count) == (
            alphabet - 1,
            alphabet - 2,
        )
        assert _six_level_word(n, 0) == b"0" * 64
    halves = Counter(_four_level_word(i)[:8] for i in range(32768, 65536))
    assert len(halves) == 256
    assert min(halves.values()) == 112
    assert 32768 * 32767 <= 2**31
    assert wide >= 2**31 * (2**31 - 1)


def test_pair_thresholds_attained_at_every_count() -> None:
    for masks in (16, 256):
        thresholds, initial = _pair_thresholds(masks)
        widths = [len(str(masks + 1)) - len(str(i + 2)) for i in range(masks)]
        # Introduce all names in order, then add the cheapest unused pairs.
        costs = sorted(
            widths[i] + widths[j]
            for i, j in product(range(masks), repeat=2)
            if i % 2 or j != i + 1
        )
        deficit = initial
        for pairs, cost in enumerate(costs, masks // 2 + 1):
            deficit += cost
            assert (
                sum(
                    max(min(pairs, mandatory), pairs - capacity)
                    for mandatory, capacity in thresholds
                )
                == deficit
            )


def test_uniform_packing_intervals() -> None:
    for first, last in ((160, 192), (2560, 3072), (163840, 196608)):
        depth = first.bit_length() - 1
        for n in (first, last):
            assert uniform_packing(n) == (depth, 1 << (1 << (depth - 1)))
            length = 1 << depth
            masks = 1 << length
            rows = 1 << n
            cells = rows // (2 * length)
            suffix = masks // 2
            assert cells >= masks
            assert cells <= suffix * (suffix // (1 << (length // 2)) - 1)
            assert 14 * length * masks * 18 * length < 5 * rows
            price = _packed_cost(n, depth)
            assert size_and_inputs(n) == (36 + 2 * n + price, n)
            assert 12 * cells + 2 * (_digits_through(cells + 1) - 2) > price
    for n in (*range(142, 271), *range(273, 523)):
        packing = uniform_packing(n)
        assert packing is not None
        depth, _ = packing
        assert size_and_inputs(n) == (36 + 2 * n + _packed_cost(n, depth), n)
    assert uniform_packing(271) is None


def test_packing_interval_endpoints_and_child_prices() -> None:
    for depth, first, last in (
        (7, 148, 256),
        (9, 536, 1021),
        (12, 4126, 8192),
        (13, 8224, 16377),
    ):
        interval = packing_interval(depth)
        assert interval is not None
        lo, hi, band = interval
        assert (lo, hi) == (first, last)
        length = 1 << depth
        masks = 1 << length
        children = 1 << (length // 2)
        wide = masks + 2 - 10 ** (_digits(masks + 1) - 1)
        suffix = min(wide, band * (band - 1)) // band * band
        capacity = suffix * (suffix // band) * (band - 1)
        if hi < 2 * length:
            assert (1 << (hi - depth)) - masks // 2 > capacity
        for n in (lo, hi):
            assert uniform_packing(n) == (depth, band)
            cells = 1 << (n - depth - 1)
            assert cells - masks // 2 <= capacity
            price = _packed_cost(n, depth)
            child_sum = _digits_through(children + 1) - 2
            band_sum = _digits_through(children + 1) - _digits_through(
                children + 1 - band
            )
            child_tape = (
                4 * cells
                + 2 * children * child_sum
                + (4 * cells - 2 * masks) // band * band_sum
            )
            assert child_tape > price
            assert 12 * cells + 2 * (_digits_through(cells + 1) - 2) > price


def test_uniform_tape_has_distinct_pairs_and_balanced_children() -> None:
    tape = [_uniform_word(3, pos, 16) for pos in range(1024)]
    assert len(set(tape[:256])) == 256
    assert set(tape[256:]) <= set(tape[112:256])
    assert len(set(zip(tape[::2], tape[1::2], strict=True))) == 512
    children = Counter(word[side::2] for word in tape for side in (0, 1))
    assert len(children) == 16
    assert set(children.values()) == {128}


def test_biased_uniform_tape_balances_grandchildren() -> None:
    tape = [_uniform_word(3, pos, 8) for pos in range(1024)]
    children = Counter(word[side::2] for word in tape[256:] for side in (0, 1))
    assert len(children) == 8
    assert set(children.values()) == {192}
    quarters = Counter(word[start::4] for word in tape for start in range(4))
    assert len(quarters) == 4
    assert set(quarters.values()) == {1024}
    assert len(set(zip(tape[::2], tape[1::2], strict=True))) == 512


def test_second_uniform_cycle_preserves_child_balance() -> None:
    band, available, start = 8, 128, 32
    tape = [_uniform_word(3, i, band, available, start) for i in range(1024)]
    pairs = list(zip(tape[::2], tape[1::2], strict=True))
    prefix = 128 + available
    assert len(set(pairs[:prefix])) == prefix
    assert set(pairs[prefix:]) <= set(pairs[128 + start : prefix])
    assert len(set(zip(pairs[::2], pairs[1::2], strict=True))) == 256
    children = Counter(word[side::2] for word in tape[256:] for side in (0, 1))
    assert len(children) == band
    assert set(children.values()) == {192}


def test_balanced_crossing_prices() -> None:
    for n in (271, *range(523, 530), 1039, 1040, 1041, 1043, 2068, 2069):
        plan = transition_plan(n)
        assert plan is not None
        assert plan.depth == full_depth(n) - 1
        assert plan.fresh is None
    plan = transition_plan(271)
    assert plan is not None
    assert size_and_inputs(271) == (36 + 2 * 271 + plan.price, 271)
    for n in (1042, 2067):
        plan = transition_plan(n)
        assert plan is not None
        assert plan.fresh is not None
    assert transition_plan(272) is None


def test_crossing_band_decoder_and_alignment() -> None:
    # 16 four-bit words, eight wide codes. Four wide ranks in the final band.
    count, band = 68, 4
    prefix = [_band_word(2, i, count, band) for i in range(2 * count)]
    tape = prefix + [_band_word(2, i, count, band) for i in range(2 * count, 280)]
    pairs = list(zip(tape[::2], tape[1::2], strict=True))
    assert len(set(pairs[:count])) == count
    assert set(pairs[count:]) <= set(pairs[count - band * (band - 1) : count])
    assert len(set(zip(pairs[::2], pairs[1::2], strict=True))) == len(pairs) // 2
    assert len({a[:2] + b[:2] for a, b in pairs[:count]}) == 16
    for j in range(0, 2 * band, 2):
        block = pairs[count + j * band : count + (j + 2) * band]
        for side in (0, 1):
            children = Counter(
                w[t::2] for pair in block[side::2] for w in pair for t in (0, 1)
            )
            assert len(children) == 4
            assert len(set(children.values())) == 1


def test_single_widest_crossing_tape() -> None:
    count, band, fresh = 99, 8, 36
    tape = [_band_word(2, i, count, band, fresh) for i in range(512)]
    pairs = list(zip(tape[::2], tape[1::2], strict=True))
    groups = list(zip(pairs[::2], pairs[1::2], strict=True))
    names = (count + 1) // 2 + fresh + 1
    assert len(set(pairs[:count])) == count
    assert len(set(groups[:names])) == names
    assert set(groups[names:]) == {groups[names - 1]}
    assert set(pairs[count:]) <= set(pairs[count - band * (band - 1) : count])
    child_order = list(dict.fromkeys(w[i::2] for w in tape for i in (0, 1)))
    assert {w[i::2] for w in pairs[-1] for i in (0, 1)} == set(child_order[-2:])


def test_three_depth_crossing_price() -> None:
    plan = three_depth_plan(272)
    assert plan is not None
    previous, boundary = _pair_peak(272, 7)
    assert plan.pairs - boundary == 967037718459200513969145526796641180747
    assert plan.price == previous - (plan.pairs - boundary)
    assert size_and_inputs(272) == (plan.price + 580, 272)


def test_three_depth_decoder_rectangle() -> None:
    masks = [_three_depth_mask(3, i) for i in range(256)]
    assert len(set(masks)) == 256
    pairs = [_three_depth_pair(i, 256, 26013, 16) for i in range(26013)]
    assert len(set(pairs)) == 26013
    rectangle = pairs[-(256 + 240) : -240]
    assert len({masks[a][:4] + masks[b][:4] for a, b in rectangle}) == 256
    by_appearance = list(dict.fromkeys(w[t::2] for w in masks for t in (0, 1)))
    assert {w[t::2] for w in masks[-4:] for t in (0, 1)} == set(by_appearance[-4:])
