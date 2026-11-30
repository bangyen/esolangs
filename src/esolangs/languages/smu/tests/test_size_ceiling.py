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


@pytest.mark.parametrize(
    ("slots", "expected"),
    [(128, 1336), pytest.param(256, 2336, marks=pytest.mark.medium)],
)
def test_ten_input_size_ceiling(slots: int, expected: int) -> None:
    """Price long names with two uses at ten and eleven inputs."""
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
    maximum = 1333 if slots == 128 else base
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
                long = upper + frequent + twice + 4 - 44
                rough = base + 4 * long - upper
                if long <= 0 or rough - 8 * above < maximum:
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
                    maximum = max(maximum, rough - penalty - refund)
    assert maximum == expected


@pytest.mark.medium
def test_frequent_long_names() -> None:
    """Eleven inputs, with a long name having three or more incoming edges."""
    # U shared upper keys with excess E=sum(r-2) satisfy 2U+E<=256.
    # At depth seven, earlier sum(r-1) plus distinct nodes <=128;
    # each parent supplies at most two edges to depth eight.
    # At most 20 keys are lower. At each use threshold j>=3 with u_j
    # upper keys, at most max(0,u_j-24) long keys meet it. Thus L long
    # names cost <=4L+max(0,E-24), with L<=104-ceil(E/2). Upper macros
    # save >=U+4E, and U>=24+L. For E>=59 this already beats 2336.
    # A long key used t times needs >=45 keys used at least t times.
    # Hence E>=25, and t>=5 would require E>=75.
    for excess in range(25, 59):
        upper_limit = (256 - excess) // 2
        for frequent, twice, single, rare_terms in _four_bit_counts():
            types = frequent + twice + single
            gap = 40 - frequent  # 44 short names less <=frequent+4 lower
            for uses in (3, 4):  # maximum use count of a long key
                if excess < (uses - 2) * (gap + 1):
                    continue
                # At thresholds 3..uses each upper count exceeds gap.
                # Their sum is <=E, so the sum of long counts is
                # <=E-(uses-2)*gap. Reserve the fourth threshold's upper
                # count when bounding how many long names have >=3 uses.
                high = excess - gap - (uses - 3) * (gap + 1)
                bad_terms = max(k for k in range(5) if (4 - k) ** 2 + uses * k >= types)
                for above in range(upper_limit + 1):
                    # Relative to 2336, before completion and inline refunds:
                    # 4L-U-4E + E-(uses-2)*gap, overcounting terminals.
                    overhead = 4 * (frequent + twice - 40) - 3 * excess
                    overhead -= (uses - 2) * gap
                    if overhead + 3 * upper_limit <= 8 * above:
                        break
                    for shared in range(upper_limit - above + 1):
                        cost = overhead + 3 * (above + shared)
                        if cost <= 8 * above:
                            continue
                        long = above + shared + frequent + twice - 40
                        for long_four in range(min(high, frequent) + 1):
                            regular = frequent - long_four
                            bad = single + 2 * twice + uses * long_four
                            if shared > regular**2 + bad:
                                continue
                            # E was already charged: reserve E slots for
                            # upper references beyond the second occurrence.
                            penalty = _slot_penalty(
                                256 - excess, above, shared, regular, bad
                            )
                            refund = 0
                            if shared >= 21:
                                # All twice-used keys now have long names.
                                # A long twice-used eight-bit block is clean
                                # unless it touches a nonregular child.
                                eight = max(
                                    0, long - above - twice - rare_terms - high - bad
                                )
                                # Rare terminals or the remaining high-use
                                # long terminals can spoil a four-bit body.
                                spoiled = min(
                                    uses * bad_terms,
                                    2 * rare_terms + uses * min(high - long_four, 4),
                                )
                                refund = 3 * (eight + max(0, twice - spoiled))
                            assert cost <= penalty + refund
