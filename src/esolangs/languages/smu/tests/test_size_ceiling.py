"""Smu size certificates, counting distinct blocks and their uses."""

from collections.abc import Iterator

import pytest


def _four_bit_counts() -> Iterator[tuple[int, int, int, int]]:
    """Frequent (>=3), twice-used, single-use, and maximum rare terminals."""
    for types in range(1, 17):
        # With k terminals used at most twice, at most (4-k)^2 four-bit
        # types avoid them and at most 2k more touch one.
        rare_terms = max(k for k in range(5) if (4 - k) ** 2 + 2 * k >= types)
        for frequent in range(types + 1):
            for twice in range(types - frequent + 1):
                yield frequent, twice, types - frequent - twice, rare_terms


def _slot_penalty(
    slots: int, above: int, shared: int, regular: int, rare_edges: int
) -> int:
    """Price slots missing before expansion and pads among the distinct blocks."""
    max_blocks = regular**2 + rare_edges
    blocks = max(shared, min(max_blocks, slots - shared - 2 * above))
    return max(8 * above, 4 * (slots - blocks - shared)) + 2 * max(
        0, blocks - (max_blocks - regular)
    )


@pytest.mark.medium
@pytest.mark.parametrize(
    ("slots", "expected"),
    [
        (128, 1336),
        pytest.param(256, 2336, marks=pytest.mark.medium),
        pytest.param(512, 4312, marks=pytest.mark.slow),
    ],
)
def test_ten_input_size_ceiling(slots: int, expected: int) -> None:
    """Price long names with two uses at ten through twelve inputs."""
    # At most 64 shared upper keys (the depth-six edge budget), plus
    # 16 four-bit keys and four terminals. Thus <=40 long names, all
    # two characters. With unit names the ceiling before upper savings
    # is 1312. An upper key of indegree r saves >=4r-7 when its fully
    # completed body is expanded, and a long name costs r+2 extra.
    # Write E=sum(r-2) over shared upper keys. At every threshold j>=3,
    # of Q keys with >=j uses, max(0,Q-44) are long and >=Q-20 are upper.
    # Thus all long-name costs beyond four consume at most E of the 4E
    # extra savings. For E>=25 the bound is <=1312+3*40-24-3*25=1333
    # (at least 24+L upper keys when there are L>0 long names).
    # Otherwise <=44 keys have >=3 uses, so all long keys have two uses.
    base = 8 * slots + 288
    maximum = 1333 if slots == 128 else 0
    for frequent, twice, single, rare_terms in _four_bit_counts():
        rare_edges = 2 * twice + single
        max_blocks = frequent**2 + rare_edges
        for above in range(
            slots // 2 + 1
        ):  # shared keys strictly above eight-bit blocks
            for shared in range(min(slots // 2 - above, max_blocks) + 1):
                upper = above + shared
                # Overcounting terminal keys can increase the price by four
                # per name and the clean-block refund by at most three.
                long = max(0, upper + frequent + twice + 4 - 44)
                rough = base + 4 * long - upper
                if rough - 8 * above < maximum:
                    continue
                # For K distinct eight-bit blocks, K+shared+E bounds their
                # slots before expanding higher macros or completing pads.
                # Each missing slot costs >=4 beyond the base saving:
                # a dummy subtree has >=5 chars/slot; a height h>=2 macro
                # adds >=(r-1)(4*2^h-8) for (r-1)*2^(h-1) new slots.
                # This also adds >=8 per higher macro. Spending 4E here
                # covers any E extra slots. Each eight-bit pad costs two
                # more chars to complete. The combined penalty is smallest
                # at the kink K=128-shared-2*above, clamped to its range.
                penalty = _slot_penalty(slots, above, shared, frequent, rare_edges)
                for long_four in range(min(twice, long) + 1):
                    refund = 0
                    if shared >= 21:  # >=5 splits, so both X and Y are compact
                        # Frequent children and short twice-used splits stay
                        # named. Only singletons, long names and up to four
                        # short twice-used pads can spoil an eight-bit body.
                        bad = rare_edges - 2 * max(0, twice - long_four - 4)
                        clean = max(0, long - above - long_four - rare_terms - bad)
                        clean += max(0, long_four - 2 * rare_terms)
                        # A clean long block (at either level) costs <=5
                        # inline: two uses refund >=3 against forcing it.
                        refund = 3 * clean
                    # Regular pads take one of the frequent children:
                    # only f(f-1) regular splits and rare_edges other keys
                    # exist. Five pads define W in the compact pass. A
                    # twice-used three-character pad refunds one extra
                    # even with a short name (five with a long name).
                    pads = shared - frequent * (frequent - 1) - rare_edges
                    if pads >= 5:
                        refund += max(0, pads - (slots - 2 * upper))
                    maximum = max(maximum, rough - penalty - refund)
    assert maximum == expected


@pytest.mark.parametrize(
    ("slots", "expected"),
    [
        pytest.param(256, 2336, marks=pytest.mark.medium),
        pytest.param(512, 4312, marks=pytest.mark.slow),
    ],
)
def test_frequent_long_names(slots: int, expected: int) -> None:
    """Bound the cases with a long name having three or more incoming edges."""
    # At the level above eight-bit blocks, earlier sum(r-1) plus the
    # distinct node count is <=slots/2. Each parent supplies at most two
    # edges, so U shared upper keys with excess E satisfy 2U+E<=slots.
    # At most 20 lower keys contribute to any use threshold. Beyond 44
    # short names, at most max(0,E-24) extra characters are owed above
    # four per long name. (All names fit two characters at these sizes.)
    base = 8 * slots + 288
    for excess in range(25, slots + 1):
        upper_limit = (slots - excess) // 2
        max_long = max(0, upper_limit - 24)
        if base + 3 * max_long - 24 - 4 * excess + max(0, excess - 24) <= expected:
            break
        for frequent, twice, single, rare_terms in _four_bit_counts():
            types = frequent + twice + single
            gap = 40 - frequent  # 44 short names less <=frequent+4 lower
            for uses in range(3, 3 + excess // (gap + 1)):
                if excess < (uses - 2) * (gap + 1):
                    continue
                # At thresholds 3..uses each upper count exceeds gap.
                # Their sum is <=E, so the sum of long counts is
                # <=E-(uses-2)*gap. Reserve the higher thresholds' upper
                # count when bounding how many long names have >=3 uses.
                high = excess - gap - (uses - 3) * (gap + 1)
                bad_terms = max(k for k in range(5) if (4 - k) ** 2 + uses * k >= types)
                for above in range(upper_limit + 1):
                    # Relative to the expected ceiling, before completion and refunds:
                    # 4L-U-4E + E-(uses-2)*gap, overcounting terminals.
                    overhead = (
                        base - expected + 4 * (frequent + twice - 40) - 3 * excess
                    )
                    overhead -= (uses - 2) * gap
                    if overhead + 3 * upper_limit <= 8 * above:
                        break
                    # Only inspect sharing counts that can exceed the bound.
                    first_shared = max(0, (8 * above - overhead) // 3 - above + 1)
                    for long_four in range(min(high, frequent) + 1):
                        regular = frequent - long_four
                        bad = single + 2 * twice + uses * long_four
                        max_blocks = regular**2 + bad
                        last_shared = min(upper_limit - above, max_blocks)
                        if last_shared < first_shared:
                            continue
                        # A long twice-used eight-bit body is clean unless
                        # it touches a nonregular child. Rare terminals or
                        # the remaining high-use long terminals can spoil
                        # a four-bit body. Five splits make X,Y compact.
                        spoiled = min(
                            uses * bad_terms,
                            2 * rare_terms + uses * min(high - long_four, 4),
                        )
                        four = max(0, twice - spoiled)
                        dirty = 40 + rare_terms + high + bad - frequent
                        # Above the delimiter threshold, each additional
                        # shared block adds three to cost and at most three
                        # to the refund. Bound the interval at its last
                        # count before pricing its missing slots and pads.
                        peak = overhead + 3 * (above + last_shared)
                        if first_shared >= 21:
                            peak -= 3 * (four + max(0, last_shared - dirty))
                        if peak <= max(
                            8 * above, 4 * (slots - excess - max_blocks - last_shared)
                        ):
                            continue
                        for shared in range(first_shared, last_shared + 1):
                            cost = overhead + 3 * (above + shared)
                            refund = (
                                3 * (four + max(0, shared - dirty))
                                if shared >= 21
                                else 0
                            )
                            # E was already charged: reserve E slots for
                            # upper references beyond the second occurrence.
                            penalty = _slot_penalty(
                                slots - excess, above, shared, regular, bad
                            )
                            assert cost <= penalty + refund


@pytest.mark.medium
def test_three_character_names() -> None:
    """Thirteen inputs admit 532 shared keys, of which at most 92 need three chars."""
    expected = 7688
    # Through the sixteen-bit level at most 256 keys share, by the
    # depth-eight edge budget. Below them are <=256+16+4 more. No
    # three-character name gets >=3 uses: on upper levels at most
    # floor(1024/3) keys have three uses, and at most 20 are lower.
    # Indeed, earlier shared indegrees fit twice the missing parents
    # at the depth-nine frontier, whose remaining edges fit 1024.
    for above in range(257):
        for shared in range(257):
            upper = above + shared
            named = upper + 20
            price = 8480 + 4 * (max(0, named - 44) + max(0, named - 440)) - upper
            max_excess = 1024 - 2 * upper
            # Completing missing slots costs four each. Spending 4E
            # covers the E extra references as in the smaller cases.
            if price + max(0, max_excess - 24) - 4 * (768 - shared) <= expected:
                continue
            for excess in range(max_excess + 1):
                cost = price - 4 * excess + max(0, excess - 24)
                if cost - 8 * above <= expected:
                    break
                cost -= _slot_penalty(1024 - excess, above, shared, 16, 0)
                if cost <= expected:
                    continue
                # With >=21 shared blocks, at least five splits define X,Y.
                # A child with >t uses has a short, kept name: a long name
                # that frequent would require 25 upper keys as frequent.
                if shared >= 21:
                    t = min(31, 2 + excess // 25)
                    rare = max(r for r in range(17) if (16 - r) ** 2 + t * r >= shared)
                    # At most E upper keys have >=3 uses. They get short
                    # names before twice-used keys, so at most max(E,44)
                    # blocks are short or have >2 uses. A rare child spoils
                    # at most t blocks. Each other twice-used long block
                    # costs <=5 inline and refunds >=3 against forcing it.
                    cost -= 3 * max(0, shared - max(excess, 44) - t * rare)
                assert cost <= expected
