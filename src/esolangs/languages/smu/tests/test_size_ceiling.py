"""Ten-input Smu size certificate, counting distinct blocks and their uses."""

from collections.abc import Iterator


def _four_bit_counts() -> Iterator[tuple[int, int, int, int]]:
    """Frequent (>=3), twice-used, single-use, and maximum rare terminals."""
    for types in range(1, 17):
        # With k terminals used at most twice, at most (4-k)^2 four-bit
        # types avoid them and at most 2k more touch one.
        rare_terms = max(k for k in range(5) if (4 - k) ** 2 + 2 * k >= types)
        for frequent in range(types + 1):
            for twice in range(types - frequent + 1):
                yield frequent, twice, types - frequent - twice, rare_terms


def test_ten_input_size_ceiling() -> None:
    """Complete the forced DAG, deduct sharing savings and inline refunds."""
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
    maximum = 1333
    for frequent, twice, single, rare_terms in _four_bit_counts():
        rare_edges = 2 * twice + single
        max_blocks = frequent**2 + rare_edges
        max_splits = frequent * (frequent - 1) + rare_edges
        for above in range(65):  # shared keys strictly above eight-bit blocks
            for shared in range(min(64 - above, max_blocks) + 1):
                upper = above + shared
                # Overcounting terminal keys can increase the price by four
                # per name and the clean-block refund by at most three.
                long = upper + frequent + twice + 4 - 44
                rough = 1312 + 4 * long - upper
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
                blocks = max(shared, min(max_blocks, 128 - shared - 2 * above))
                penalty = max(8 * above, 4 * (128 - blocks - shared))
                penalty += 2 * max(0, blocks - max_splits)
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
    assert maximum == 1336
