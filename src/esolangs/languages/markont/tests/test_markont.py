"""Tests for the Markont interpreter: the page example and one test per rule."""

import re
from itertools import pairwise
from pathlib import Path
from random import Random

import pytest

from esolangs.exceptions import ProgramError
from esolangs.generation.template import InputSlot
from esolangs.languages.markont import interpreter as machine
from esolangs.languages.markont.generator import _shortest, _wrap
from esolangs.languages.markont.interpreter import _Machine, run
from esolangs.languages.markont.tests import markont_model as model
from esolangs.runtime import persistent
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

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
    """The state at exit, a ``SYMBOL PRICE`` line each, then a line an order.

    The rules below pin prices and orders; the line format is pinned once, by
    the page example.
    """
    io = ScriptedIO()
    run(code, io)
    book, *prices = io.getvalue().splitlines()
    orders = book.removeprefix("Book:").strip()
    lines = [" ".join(line.removeprefix("Price ").split(": ")) for line in prices]
    lines += orders.split(", ") if orders else []
    return "".join(line + "\n" for line in lines)


def test_page_example_ends_at_four() -> None:
    # "The resulting last trade price of A is 4", and the book is "BUY 1 A
    # LIMIT 3, SELL 3 A LIMIT 4, SELL 4 A LIMIT 6"; trading at the incoming
    # order's price or first-in-first-out would not reach them.
    book = "BUY 1 A LIMIT 3\nSELL 3 A LIMIT 4\nSELL 4 A LIMIT 6\n"
    assert _out(_PAGE) == "A 4\n" + book
    io = ScriptedIO()
    run(_PAGE, io)
    assert io.getvalue() == (
        "Book: BUY 1 A LIMIT 3, SELL 3 A LIMIT 4, SELL 4 A LIMIT 6\nPrice A: 4\n"
    )


def test_a_trade_is_at_the_resting_orders_price() -> None:
    assert _out(
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 BUY 1 A LIMIT 9 SELL 1 A LIMIT 2}"
    ) == ("Z 1\nA 9\n")


def test_a_sell_takes_the_highest_crossed_buy() -> None:
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "BUY 1 A LIMIT 3 BUY 1 A LIMIT 8 SELL 1 A LIMIT 2}"
    )
    assert _out(code) == "Z 1\nA 8\nBUY 1 A LIMIT 3\n"


def test_a_buy_takes_the_lowest_crossed_sell() -> None:
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "SELL 1 A LIMIT 8 SELL 1 A LIMIT 3 BUY 1 A LIMIT 9}"
    )
    assert _out(code) == "Z 1\nA 3\nSELL 1 A LIMIT 8\n"


def test_an_uncrossed_order_rests() -> None:
    # The BUY at 2 does not cross the SELL at 5, so the later BUY trades at 5.
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "SELL 1 A LIMIT 5 BUY 1 A LIMIT 2 BUY 1 A LIMIT 6}"
    )
    assert _out(code) == "Z 1\nA 5\nBUY 1 A LIMIT 2\n"


def test_crossing_a_market_order_halts() -> None:
    # The SELL MARKET rests; the BUY crosses it and the run stops before Z's
    # second trade, the MARKET order still resting.
    code = "when(Z<1){SELL 1 A MARKET BUY 1 A LIMIT 1 BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1}"
    assert _out(code) == "Z 0\nA 0\nSELL 1 A MARKET\n"


def test_copies_are_placed_one_at_a_time() -> None:
    # Three resting BUYs at 4; two SELLs each trade with one, the third rests.
    code = (
        "when(Z<1){BUY 1 Z LIMIT 1 SELL 1 Z LIMIT 1 "
        "BUY 3 A LIMIT 4 SELL 2 A LIMIT 0 SELL 1 A LIMIT 5}"
    )
    assert _out(code) == "Z 1\nA 4\nBUY 1 A LIMIT 4\nSELL 1 A LIMIT 5\n"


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


def _dump(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_every_row_ends_on_one_dump_but_the_answer(n: int) -> None:
    """Two final dumps: rows differ only in O's price, never in a dump's length.

    Every table at n <= 3; random, sparse and alternating ones above.
    """
    size = 1 << n
    if n <= 3:
        tables = [f"{t:0{size}b}" for t in range(1 << size)]
    else:
        tables = [_random(n), "01" * (size // 2), "0" * (size - 1) + "1"]
    for table in tables:
        parts = _shortest(table)
        dumps = {_dump(_fill(parts, row, n)) for row in range(size)}
        assert len({re.sub(r"(?m)^Price O: [01]$", "", d) for d in dumps}) == 1, (
            table,
            dumps,
        )


def test_the_two_dumps_are_pinned() -> None:
    """Table 0110 ended on ``Book:`` (28 chars) or a bid and an ask (64)."""
    parts = _shortest("0110")
    assert {_dump(_fill(parts, row, 2)) for row in range(4)} == {
        f"Book: SELL 1 A MARKET\nPrice O: {answer}\nPrice A: 0\n" for answer in "01"
    }


def _endings(code: str) -> set[str]:
    """O's price at every end some sequence of block choices reaches.

    The page runs "an arbitrary active 'when' block"; the package runs the first.
    """
    image = machine._Image(code)
    o = image.symbols.index("O")
    start = machine._initial(image)
    todo, seen, ends = [start], set(), set()
    while todo:
        state = todo.pop()
        key = (*map(persistent.flatten, state[:2]), state[2], state[4])
        if key in seen:
            continue
        seen.add(key)
        prices, _, active, _, halted = state
        if halted or not active:
            ends.add(str(persistent.flatten(prices)[o]))
            continue
        for block in active:
            after = (*state[:3], machine._next(image, block, 0), state[4])
            while after[3] is not None and not after[4]:
                after = machine._advance(after, image, bulk=True)
            todo.append(after)
    return ends


def _fill(parts: list[str | InputSlot], row: int, n: int) -> str:
    digits = iter(f"{row:0{n}b}")
    return "".join(p if isinstance(p, str) else next(digits) for p in parts)


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_every_choice_of_block_gives_the_rows_answer(n: int) -> None:
    """Random, constant, sparse and alternating tables, every row."""
    size = 1 << n
    tables = [_random(n), "0" * size, "1" * size, "01" * (size // 2)]
    tables.append("0" * (size - 1) + "1")
    for table in tables:
        parts = _shortest(table)
        for row in range(size):
            assert _endings(_fill(parts, row, n)) == {table[row]}, (table, row)


def test_nested_guards_answer_by_the_block_chosen() -> None:
    """Positive control: the earlier route's blocks ``B > t`` overlap."""
    code = (
        "when(B<1){BUY 1 B LIMIT 111 SELL 1 B LIMIT 0}"
        "when(B>110){BUY 1 O MARKET SELL 1 O MARKET}"
        "when(B>100){SELL 1 O LIMIT 1 BUY 2 O MARKET}"
    )
    assert _endings(code) == {"0", "1"}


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
