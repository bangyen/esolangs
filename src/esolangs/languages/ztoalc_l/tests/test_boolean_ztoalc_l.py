"""ZTOALC L generator tests."""

import random
from bisect import bisect_right
from itertools import pairwise
from unittest.mock import patch

import pytest

from esolangs.languages.ztoalc_l import generator, interpreter
from tests.generators.boolean_runners import _runner, assert_runner_rows
from tests.support.witness_tables import parity

run_ztoalc_l = _runner("ztoalc_l")


def _tables(n: int, seed: int) -> list[str]:
    rnd = random.Random(seed)
    size = 1 << n
    return [
        "".join(rnd.choice("01") for _ in range(size)),
        "0" * size,
        "1" * size,
        parity(n),
        "0" * (size - 1) + "1",
    ]


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_every_row(n: int) -> None:
    for table in _tables(n, n):
        assert_runner_rows(run_ztoalc_l, generator.ztoalc_l(table), table)


def test_no_unwritten_cell_is_read() -> None:
    """The page leaves new cells unstated, so answers cannot depend on them."""
    for n in (1, 3, 5):
        for table in _tables(n, 100 + n):
            program = generator.ztoalc_l(table)
            with patch.object(interpreter, "_NEW_CELL", 7):
                assert_runner_rows(run_ztoalc_l, program, table)


def test_every_row_n8_random() -> None:
    table = _tables(8, 8)[0]
    assert_runner_rows(run_ztoalc_l, generator.ztoalc_l(table), table)


def test_shared_subfunctions_share_one_landing_id() -> None:
    """Rows of the prefix sweep name a subfunction id, not the row's bits."""
    n = 12
    assert generator.choose_m(n) == 2
    table = ("0110" + "1111") * (1 << (n - 3))
    program = generator.ztoalc_l(table)
    ids = {line for line in program.split("\n") if line.startswith("y = ")}
    assert ids == {"y = 0", "y = 1"}


def test_the_split_grows_with_n() -> None:
    assert [generator.choose_m(n) for n in (8, 12, 16, 20, 25, 40)] == [
        1,
        2,
        2,
        3,
        3,
        4,
    ]


def _collatz(u: int) -> int:
    return 3 * u + 1 if u & 1 else u // 2


C = _collatz


def _check(n: int, m: int, n2: int) -> None:
    """Recheck a plan from its positions alone, apart from the ladder search.

    Every placed run and line is disjoint from every other and from the lines
    walks need blank, and every Collatz link the program uses holds.
    """
    p = generator.plan(n, m, n2)
    r, e2, k, q1, p1, h2, a = (p[x] for x in ["R", "E2", "K", "Q1", "P1", "h2", "a"])
    l1, l2 = p["L1"], p["L2"]
    fill, start = p["fill"], p["start"]
    p2 = l2["P"]
    ladder = p["ladder"]
    runs = [
        (k - e2, k),
        (p2 - 1 - l2["d"], 2 * k),
        (p1 - 1 - l1["d"], p1 + 4 * r),
        (p1 // 2, p1 // 2 + 2 * r),
        (p1 // 4, p1 // 4 + r),
    ]
    # Lines a walk passes blank (powers of two to K, the descent's lower
    # points, the ladder's rung tops) count as placed: nothing else may sit there.
    pts = [2, start // 2, start, k, 2 * k] + [h2 << j for j in range(1, a + 1)]
    pts += [1 << j for j in range(2, p["b2"])]
    for loop in (l1, l2, fill):
        ell, e, c, lo = loop["ell"], loop["e"], loop["c"], loop["lo"]
        runs += [(2 * ell - e, 2 * ell), (lo, c)]
        pts += [ell, 2 * ell, c, 3 * c + 1, (3 * c + 1) // 2]
        assert C(loop["q"]) == 2 * ell - e, "exit"
        assert C(2 * ell) == ell, "exit"
        assert lo <= loop["q"] < c, "exit"
        assert c % 4 == 1, "loop"
        assert C((3 * c + 1) // 2) == lo, "loop"
    for loop in (l1, l2):
        assert C(loop["ell"]) == loop["P"] - 1 - loop["d"], "into sweep"
    assert C(start) == start // 2, "fill chain"
    assert fill["lo"] <= C(start // 2) <= fill["q"], "fill chain"
    assert C(fill["ell"]) == ladder[0][0], "fill exits onto the ladder"
    for (q, top), (q2, _) in pairwise(ladder):
        assert q < top, "rung"
        assert top % 2 == 1, "rung"
        assert C(top) == q2, "rung"
    for q, top in ladder:
        runs.append((q, top))
        pts.append(top)
    assert l1["lo"] <= C(ladder[-1][1]) <= l1["q"], "the ladder ends in loop 1"
    assert len(set(pts)) == len(pts), "dup point"
    rs = sorted(runs)
    for (x, y), (x2, y2) in pairwise(rs):
        assert y <= x2, ("runs overlap", (x, y), (x2, y2))
    starts = [x for x, _ in rs]
    for x in pts:
        i = bisect_right(starts, x)
        assert not (i and x < rs[i - 1][1]), ("point in run", x, rs[i - 1])
    assert h2 % 2 == 0, "descent"
    assert h2 & (h2 - 1), "descent"
    assert l2["lo"] <= h2 < l2["q"], "descent"
    assert p1 // 4 + r == q1, "landing"
    assert p1 % 4 == 0, "landing"


@pytest.mark.parametrize("hi", [60])
def test_layout_is_collision_free(hi: int) -> None:
    """For every n2 to n = 60 (n = 200 in 87 s, 2026-12-21)."""
    for n in range(2, hi + 1):
        m = min(generator.choose_m(n), n - 1)
        for n2 in range(m + 1, m + min(n - m, 1 << m) + 1):
            _check(n, m, n2)


def test_print_is_line_two() -> None:
    assert generator.ztoalc_l("0110").split("\n")[1] == "print o"
