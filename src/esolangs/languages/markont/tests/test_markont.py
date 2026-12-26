"""Tests for the Markont interpreter: the page example and one test per rule."""

import re
from itertools import pairwise
from pathlib import Path
from random import Random

import pytest

import esolangs
from esolangs.exceptions import ProgramError
from esolangs.generation.template import InputSlot
from esolangs.generation.wrap import balance_score
from esolangs.languages.markont import generator
from esolangs.languages.markont.generator import (
    _length,
    _packed,
    _row_inputs,
    _shortest,
    _spell,
    _wrap,
)
from esolangs.languages.markont.interpreter import _Machine, run
from esolangs.languages.markont.tests import markont_model as model
from esolangs.languages.markont.walk import walk
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.generator_support import row_bits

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
    assert _out(
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 BUY 1 A LIMIT 9 SELL 1 A LIMIT 2}"
    ) == ("Z 1\nA 9\n")


def test_a_sell_takes_the_highest_crossed_buy() -> None:
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "BUY 1 A LIMIT 3 BUY 1 A LIMIT 8 SELL 1 A LIMIT 2}"
    )
    assert _out(code) == "Z 1\nA 8\n"


def test_a_buy_takes_the_lowest_crossed_sell() -> None:
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "SELL 1 A LIMIT 8 SELL 1 A LIMIT 3 BUY 1 A LIMIT 9}"
    )
    assert _out(code) == "Z 1\nA 3\n"


def test_an_uncrossed_order_rests() -> None:
    # The BUY at 2 does not cross the SELL at 5, so the later BUY trades at 5.
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "SELL 1 A LIMIT 5 BUY 1 A LIMIT 2 BUY 1 A LIMIT 6}"
    )
    assert _out(code) == "Z 1\nA 5\n"


def test_crossing_a_market_order_halts() -> None:
    # The SELL MARKET rests; the BUY crosses it and the run stops before Z's
    # second trade.
    code = "when(Z<1){SELL 1 A MARKET BUY 1 A LIMIT 1 BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1}"
    assert _out(code) == "Z 0\nA 0\n"


def test_copies_are_placed_one_at_a_time() -> None:
    # Three resting BUYs at 4; two SELLs each trade with one.
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "BUY 3 A LIMIT 4 SELL 2 A LIMIT 0 SELL 1 A LIMIT 5}"
    )
    assert _out(code) == "Z 1\nA 4\n"


def test_bulk_blocks_pass_through_the_single_steps_states() -> None:
    rng = Random(20261224)
    fates = {"pass": 0, "leap": 0, "halt": 0, "endless": 0}
    for _ in range(400):
        # The first block rests many orders; the others trade them away.
        once = "BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1"
        rests = " ".join(
            f"{rng.choice(('BUY', 'SELL'))} {rng.choice((1, 3, 40))} "
            f"{rng.choice('AB')} LIMIT {rng.randrange(5)}"
            for _ in range(5)
        )
        blocks = [f"when(Z<1){{{once} {rests}}}"]
        for _ in range(3):
            orders = " ".join(
                f"{rng.choice(('BUY', 'SELL'))} {rng.randrange(4)} {rng.choice('AB')} "
                + rng.choice(("MARKET", *(f"LIMIT {p}" for p in range(7))))
                for _ in range(rng.randrange(4))
            )
            test = f"{rng.choice('AB')}{rng.choice('<>')}{rng.randrange(6)}"
            blocks.append(f"when({test}){{{orders}}}")
        code = "".join(blocks)
        single, bulk = _Machine(code, ScriptedIO()), _Machine(code, ScriptedIO())
        # Bulk states may skip chosen blocks, but each is one the steps reach.
        for _ in range(60):
            if bulk.halted:
                break
            if not bulk.bulk():
                bulk.step()
            chosen = 0
            for _ in range(3000):
                if single.snapshot() == bulk.snapshot():
                    break
                single.step()
                chosen += single.state[3] is None
            if single.snapshot() != bulk.snapshot():
                raise AssertionError(code)
            fates["halt" if bulk.halted else "leap" if chosen > 1 else "pass"] += 1
        fates["endless"] += not bulk.halted
    assert min(fates.values()) > 20, fates


def test_the_first_active_block_runs_and_repeats_while_active() -> None:
    # Both blocks start active; the first lays SELLs at 2, 4 and 6, then the
    # second trades up the ladder until A > 4.
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 SELL 1 A LIMIT 2 "
        "SELL 1 A LIMIT 4 SELL 1 A LIMIT 6}"
        "when(A<5){BUY 1 A LIMIT 9}"
    )
    assert _out(code) == "Z 1\nA 6\n"


@pytest.mark.parametrize(
    "code",
    [
        "when(A<1){BUY 1 a LIMIT 1}",
        "when(A=1){}",
        "BUY 1 A",
        "when(A<1){BUY1A LIMIT 1}",
        "when(A<\u0663){BUY 1 A LIMIT 3 SELL 1 A LIMIT 3}",  # numbers are ASCII
    ],
)
def test_text_outside_the_grammar_is_rejected(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


def _wrong(parts: list[str | InputSlot], table: str) -> list[int]:
    """Rows the template misses."""
    n = len(table).bit_length() - 1
    wrong = []
    for row in range(1 << n):
        bits = iter(f"{row:0{n}b}")
        out = _out("".join(p if isinstance(p, str) else next(bits) for p in parts))
        if f"O {table[row]}" not in out.splitlines():
            wrong.append(row)
    return wrong


def _random(n: int) -> str:
    return f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"


@pytest.mark.parametrize("n", [1, 2, 3])
def test_every_small_table_is_answered(n: int) -> None:
    size = 1 << n
    for table in range(1 << size):
        bits = f"{table:0{size}b}"
        assert _wrong(_shortest(bits), bits) == []


@pytest.mark.parametrize("slots", range(4))
def test_packed_rows_answer_every_row(
    slots: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Random, repeating and sparse chunks, whether or not the program ships."""
    monkeypatch.setattr(generator, "_SLOT_INPUTS", slots)
    for table in (_random(6), "0110" * 8 + "0" * 24 + "1" * 8, "0" * 63 + "1"):
        for q in range(1, max(_row_inputs(6)) + 1):
            assert _wrong(_packed(table, 0, 0, q), table) == []
    # An ignored input before and one after.
    padded = "".join(bit * 2 for bit in _random(5)) * 2
    assert _wrong(_packed(_random(5), 1, 1, 3), padded) == []
    if not slots:
        _check_walks()


def _check_walks() -> None:
    """Walks answer every row, ignored inputs among them."""
    used = [0, 2, 3, 5]
    for rule in (0b1101, 0b0110, 0b1000):
        for inputs in (used, [*range(6)]):
            bits = [[row >> 5 - i & 1 for i in inputs] for row in range(64)]
            table = "".join(
                str(rule >> 2 * (sum(b) % 2) + (b[-1] & b[-2]) & 1) for b in bits
            )
            parts = walk(table, 6, inputs)
            assert parts is not None
            assert _wrong(_spell(parts), table) == []
    adjacent = "".join(str(int(row & row >> 1 > 0)) for row in range(1 << 12))
    assert _length(_shortest(adjacent)) == 878


def test_a_count_off_by_one_misses_a_row() -> None:
    """Positive control for the sweeps above."""
    table = _random(4)
    parts = _packed(table, 0, 0, 3)
    assert _wrong(parts, table) == []
    last = parts[-1]
    assert isinstance(last, str)
    count = re.search(r"BUY (\d+) O", last)
    assert count is not None
    parts[-1] = last.replace(count[0], f"BUY {int(count[1]) + 1} O", 1)
    assert _wrong(parts, table)


@pytest.mark.parametrize(
    "ignored", [(0,), (1,), (2,), (3,), (4,), (5,), (0, 5), (2, 3)]
)
def test_ignored_inputs_are_dropped_wherever_they_stand(
    ignored: tuple[int, ...],
) -> None:
    table = "".join(
        _random(6)[
            sum(1 << 5 - i for i in range(6) if row >> 5 - i & 1 and i not in ignored)
        ]
        for row in range(64)
    )
    assert _wrong(_shortest(table), table) == []


@pytest.mark.medium
def test_sixteen_rows_a_count() -> None:
    """A count of 16 rows ships from n=9, too slow to run whole; forced at n=5."""
    table = _random(5)
    parts = _packed(table, 0, 0, 4)
    for row in (0, 1, 15, 30):
        source = "".join(
            p if isinstance(p, str) else f"{row:05b}"[sum(map(_slot, parts[:i]))]
            for i, p in enumerate(parts)
        )
        assert f"O {table[row]}" in _out(source).splitlines()


def _slot(part: str | InputSlot) -> bool:
    return not isinstance(part, str)


def test_line_breaks_keep_the_answer() -> None:
    """Every width leaves each literal whole."""
    table = _random(5)
    parts = _shortest(table)
    whole = "".join(p if isinstance(p, str) else "1" for p in parts)
    for width in range(1, 60):
        source = _wrap(parts, width).source.replace("$", "1")
        # A break replaces the space before it.
        assert "".join(source.split()) == "".join(whole.split())
        assert _out(source) == _out(whole)


def test_balanced_lines_show_their_blocks() -> None:
    """Orders are indented, counts share a column, a ``when`` line takes the ``}``."""
    parts = _shortest(_random(5))
    for width in range(16, 50):
        lines = _wrap(parts, width).source.split("\n")
        orders = [line for line in lines if not line.startswith(("}", "when"))]
        assert orders
        assert all(re.match(r" (BUY  |SELL )[^ ]", line) for line in orders)
        assert not any(
            above.endswith("}") and below.lstrip().startswith("when")
            for above, below in pairwise(lines)
        )
        assert lines[0].startswith("when")
        assert lines[-1] == "}"
        source = "\n".join(lines)
        assert len(re.findall(r"(?:^|\} )when \(\w [<>] \d+\) \{", source)) == (
            source.count("when")
        )
        assert all(lines)


def test_a_balanced_layout_need_not_be_of_the_shortest_program() -> None:
    """Eight weighted inputs past half: the shortest one's least side is 47."""
    weights = 3, 2, 4, 3, 1, 3, 2, 3
    rows = [f"{row:08b}" for row in range(256)]
    table = "".join(
        str(int(2 * sum(w for w, x in zip(weights, row, strict=True) if x == "1") > 21))
        for row in rows
    )
    parts = _shortest(table)
    layouts = (_wrap(parts, width).source for width in range(16, 80))
    assert min(balance_score(layout)[0] for layout in layouts) == 47
    artifact = esolangs.generate("Markont", table, balance=True)
    assert balance_score(str(artifact.source))[0] == 46
    for row in range(0, 256, 5):
        assert artifact.evaluate(row_bits(row, 8)).answer == table[row]


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    page = """when ( A < 3 ) { BUY 3 A LIMIT 3 BUY 1 A LIMIT 4 BUY 4 A LIMIT 5
        BUY 1 A LIMIT 6 BUY 5 A LIMIT 7 SELL 1 A MARKET } when ( A > 6 ) {
        SELL 2 A LIMIT 7 SELL 7 A LIMIT 6 SELL 1 A LIMIT 5 SELL 8 A LIMIT 4
        SELL 2 A LIMIT 3 BUY 1 A MARKET }"""
    examples = [
        " ".join(page.split()),
        " ".join((Path(__file__).parents[1] / "markont.txt").read_text().split()),
    ]
    corpus = [*model.programs(138325, 1500, examples), *generated("Markont", 1, 60)]
    # Control: a copy where a LIMIT order trades at its own price, not B's.
    broken = broken_copy(
        model,
        "            last[sy] = b\n",
        "            last[sy] = b if price is None else price\n",
    )
    kinds = match_model("Markont", model.run, corpus, 1000, control=broken)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100
