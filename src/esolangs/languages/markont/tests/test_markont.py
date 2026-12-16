"""Tests for the Markont interpreter: the page example and one test per rule."""

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.markont.interpreter import run
from esolangs.runtime.io import ScriptedIO

_PAGE = """
when ( A < 3 ) {
  BUY 3 A LIMIT 3
  BUY 1 A LIMIT 4
  BUY 4 A LIMIT 5
  BUY 1 A LIMIT 6
  BUY 5 A LIMIT 7
  SELL 1 A MARKET
}

when ( A > 6 ) {
  SELL 2 A LIMIT 7
  SELL 7 A LIMIT 6
  SELL 1 A LIMIT 5
  SELL 8 A LIMIT 4
  SELL 2 A LIMIT 3
  BUY 1 A MARKET
}
"""


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_page_example_ends_at_four() -> None:
    # "The resulting last trade price of A is 4"; trading at the incoming
    # order's price or first-in-first-out would not reach it.
    assert _out(_PAGE) == "A 4\n"


def test_a_trade_is_at_the_resting_orders_price() -> None:
    assert _out("when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1BUY1A LIMIT9SELL1A LIMIT2}") == (
        "Z 1\nA 9\n"
    )


def test_a_sell_takes_the_highest_crossed_buy() -> None:
    code = "when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1BUY1A LIMIT3BUY1A LIMIT8SELL1A LIMIT2}"
    assert _out(code) == "Z 1\nA 8\n"


def test_a_buy_takes_the_lowest_crossed_sell() -> None:
    code = "when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1SELL1A LIMIT8SELL1A LIMIT3BUY1A LIMIT9}"
    assert _out(code) == "Z 1\nA 3\n"


def test_an_uncrossed_order_rests() -> None:
    # The BUY at 2 does not cross the SELL at 5, so the later BUY trades at 5.
    code = "when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1SELL1A LIMIT5BUY1A LIMIT2BUY1A LIMIT6}"
    assert _out(code) == "Z 1\nA 5\n"


def test_crossing_a_market_order_halts() -> None:
    # The SELL MARKET rests; the BUY crosses it and the run stops before Z's
    # second trade.
    code = "when(Z<1){SELL1A MARKET BUY1A LIMIT1BUY1Z LIMIT1SELL1Z LIMIT1}"
    assert _out(code) == "Z 0\nA 0\n"


def test_copies_are_placed_one_at_a_time() -> None:
    # Three resting BUYs at 4; two SELLs each trade with one.
    code = "when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1BUY3A LIMIT4SELL2A LIMIT0SELL1A LIMIT5}"
    assert _out(code) == "Z 1\nA 4\n"


def test_the_first_active_block_runs_and_repeats_while_active() -> None:
    # Both blocks start active; the first lays SELLs at 2, 4 and 6, then the
    # second trades up the ladder until A > 4.
    code = (
        "when(Z<1){BUY1Z LIMIT1SELL1Z LIMIT1SELL1A LIMIT2SELL1A LIMIT4SELL1A LIMIT6}"
        "when(A<5){BUY1A LIMIT9}"
    )
    assert _out(code) == "Z 1\nA 6\n"
    _check_interval_parts_cutoff()


@pytest.mark.parametrize("code", ["when(A<1){BUY1a LIMIT1}", "when(A=1){}", "BUY1A"])
def test_text_outside_the_grammar_is_rejected(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


@pytest.mark.parametrize("n", [6, 10, 11])
def test_ordered_pairs_respect_the_sweep_bound(n: int) -> None:
    from esolangs import Language
    from esolangs.languages.markont.interpreter import _Machine
    from esolangs.languages.markont.proof_formulas import execution_terms
    from esolangs.languages.markont.tests.resource_witnesses import resource_tables

    language = Language("Markont")
    template = language.generate(resource_tables(n)[0])
    source = language.instantiate(template, [0] * n).source
    machine = _Machine(source, ScriptedIO())
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    assert "O 1" in machine.io.getvalue().splitlines()
    assert steps <= execution_terms(n, template.source)["E"]


@pytest.mark.parametrize("n", range(7, 11))
def test_each_interval_route_attains_its_bound(n: int) -> None:
    from esolangs.generation.projection import essential_inputs
    from esolangs.languages.markont.generator import _interval_parts
    from esolangs.languages.markont.proof_formulas import route_bound
    from esolangs.languages.markont.tests.resource_witnesses import route_table

    for k in range(1, 6):
        table = route_table(n, k)
        parts = _interval_parts(table, n, essential_inputs(table, n), k)
        size = sum(len(p) if isinstance(p, str) else 1 for p in parts)
        assert size == route_bound(n, k), k


@pytest.mark.parametrize("n", range(1, 6))
def test_single_letter_size_profiles(n: int) -> None:
    from functools import cache

    from esolangs.languages.markont.proof_formulas import level_caps, size_terms
    from esolangs.languages.markont.tests.resource_witnesses import _size_table

    caps = level_caps(n)

    @cache
    def upper(depth: int, parents: int) -> int:
        if not parents:
            return 0
        best = 0
        for nodes in range(min(caps[depth + 1], 2 * parents) + 1):
            for leaf in (0, 1):
                children = nodes + leaf
                if not 1 <= children <= 2 * parents:
                    continue
                prices = (
                    [50] * (children * (children - 1))
                    + [38, 37] * children
                    + [25] * nodes
                )
                if len(prices) >= parents:
                    block = 36 * parents + sum(sorted(prices, reverse=True)[:parents])
                    sweep = 72 + 37 * children + 61 * leaf
                    best = max(best, block + sweep + upper(depth + 1, nodes))
        return best

    from esolangs.languages.markont.generator import markont

    assert len(markont(_size_table(n))) <= 61 + 37 * n + upper(0, 1)
    # `upper` is the pre-round-4 bound (it prices both sweeps over the
    # union of their targets); the provider was tightened below it in
    # round 4 (per-side sweep pricing) and again at n=6 in round 7
    # (transition sweep 316, not 320), so S now sits strictly under it.
    # Attainment of S is enforced by the scaling formula tests.
    assert size_terms(n, "")["S"] <= 61 + 37 * n + upper(0, 1)


@pytest.mark.parametrize("short", range(15))
def test_transition_pair_cover(short: int) -> None:
    from itertools import islice

    from esolangs.languages.markont.tests.resource_witnesses import (
        _pairs,
        _transition_cover,
    )

    # Fifteen nonzero masks, with the width boundary at every possible rank.
    wide = 15 - short
    widths = [1] * short + [2] * wide
    for parents in (8, 16, 32, 64, 128):
        cover = _transition_cover(short, wide, parents)
        seen = set(cover)
        fill = (p for p in _pairs(widths, 1, 14) if p not in seen)
        pairs = [*cover, *islice(fill, parents - len(cover))]
        assert len(set(pairs)) == parents
        assert all(i >= 0 and j >= 0 and i != j for i, j in pairs)
        names = dict.fromkeys(i for pair in pairs for i in pair if i != 14)
        assert list(names) == list(range(14))
        assert any(14 in pair for pair in pairs)
        excess = parents - wide * (wide - 1)
        loss = sum(i < short for pair in pairs for i in pair)
        assert loss == max(short, excess, 2 * excess - 2 * wide * short)


def _check_interval_parts_cutoff() -> None:
    """Exercise both sides of the n=7 split-price-interval switch."""
    import esolangs
    from scripts.docs import evidence

    language = esolangs.Language("Markont")
    for witness in evidence.construction_boundaries("Markont")["interval_parts_cutoff"]:
        n = witness.arity
        table = witness.table()
        template = esolangs.generate("Markont", table)
        for row in (0, 1, 1 << (n - 1), (1 << n) - 1):
            inst = language.instantiate(template, [int(b) for b in f"{row:0{n}b}"])
            out = esolangs.run("Markont", inst.source).unwrap()
            assert esolangs.read_answer("Markont", out.output) == table[row]


@pytest.mark.parametrize(("ignored", "k", "q"), [(5, 1, 1), (4, 2, 1)])
def test_an_ignored_input_before_the_tail_splits_at_the_gap(
    ignored: int, k: int, q: int
) -> None:
    """A gap just before the last ``k`` inputs ships a ``k``-bit split.

    Its A-span skips the ignored input, which reads and drops a slot.
    Random 1847 over the other six inputs.
    """
    import random

    import esolangs
    from esolangs.languages.markont import generator

    base = format(random.Random(1847).getrandbits(64), "064b")
    low = 6 - ignored
    table = "".join(
        base[(r >> (low + 1)) << low | r & ((1 << low) - 1)] for r in range(128)
    )
    used = [i for i in range(7) if i != ignored]
    split = generator._interval_parts(table, 7, used, k, q)
    assert generator._best_parts(table) == split
    language = esolangs.Language("Markont")
    template = esolangs.generate("Markont", table)
    for row in range(128):
        inst = language.instantiate(template, [int(b) for b in f"{row:07b}"])
        out = esolangs.run("Markont", inst.source).unwrap()
        assert esolangs.read_answer("Markont", out.output) == table[row]


def test_four_read_inputs_race_only_splits_with_an_a_span() -> None:
    """With four of seven inputs read, ``k = 4`` and ``5`` leave no A-span."""
    import random
    from unittest.mock import patch

    import esolangs
    from esolangs.languages.markont import generator

    base = format(random.Random(1847).getrandbits(16), "016b")
    kept = [0, 2, 4, 6]
    table = "".join(
        base[sum(((r >> (6 - i)) & 1) << (3 - j) for j, i in enumerate(kept))]
        for r in range(128)
    )
    built: set[int] = set()
    split = generator._interval_parts

    def record(table: str, total: int, used: list[int], k: int, q: int) -> object:
        built.add(k)
        return split(table, total, used, k, q)

    with patch.object(generator, "_interval_parts", record):
        generator._best_parts(table)
    assert built == {1, 2, 3}
    language = esolangs.Language("Markont")
    template = esolangs.generate("Markont", table)
    for row in range(128):
        inst = language.instantiate(template, [int(b) for b in f"{row:07b}"])
        out = esolangs.run("Markont", inst.source).unwrap()
        assert esolangs.read_answer("Markont", out.output) == table[row]


@pytest.mark.parametrize(("k", "q"), [(3, 1), (4, 2), (5, 3)])
def test_slot_splits_answer_every_row(k: int, q: int) -> None:
    """A run activating ``2^q``-row slots answers every row, forced at n=7.

    q=3 ships only from n=17 (1.07x there, 1.40x at n=20), so it is forced.
    """
    import random
    from unittest.mock import patch

    import esolangs
    from esolangs.generation.projection import essential_inputs
    from esolangs.languages.markont import generator

    table = format(random.Random(1847).getrandbits(128), "0128b")
    split = generator._interval_parts(table, 7, essential_inputs(table, 7), k, q)
    language = esolangs.Language("Markont")
    with patch.object(generator, "_best_parts", lambda _: split):
        template = esolangs.generate("Markont", table)
    for row in range(128):
        inst = language.instantiate(template, [int(b) for b in f"{row:07b}"])
        out = esolangs.run("Markont", inst.source).unwrap()
        assert esolangs.read_answer("Markont", out.output) == table[row]
