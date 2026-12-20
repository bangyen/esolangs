"""Two stacks on a ring, as words and as lists: docs/proofs/efficiency.md."""

from __future__ import annotations

import random
from collections.abc import Iterator
from itertools import pairwise

from tests.support import middle_queues, turning_ring
from tests.support.counter_machine import Machine
from tests.support.cyclic_words import simulate as read_bits
from tests.support.turning_ring import BLANK, CELLS, END, MIDDLE, Ring, State
from tests.support.two_stacks import LONG, random_machines, reversal, simulate


def _cases(count: int) -> Iterator[tuple[Machine, tuple[str, str]]]:
    """Yield machines and the stacks that they leave."""
    long = reversal("".join(random.Random(0).choices("01", k=LONG)))
    for machine in [long, *random_machines(count)]:
        ran = simulate(machine, 1000)
        assert ran
        yield machine, (ran[1][0], ran[1][1])


def test_cyclic_tag_systems_leave_the_stacks_that_the_simulator_does() -> None:
    for machine, expected in _cases(60):
        ring = turning_ring.from_stacks(machine)
        system = turning_ring.lower(ring, END + MIDDLE + BLANK)
        ran = turning_ring.run_system(system, 10**6)
        assert ran
        last = "".join(str(symbol[-1]) for symbol in ran[0])
        assert turning_ring.stacks(last) == expected, machine


def test_cost_is_polynomial_where_counters_take_exponential_time() -> None:
    """Twice the bits take less than ``2^6`` times as many steps."""
    cost = []
    for size in (6, 12, 24, 48):
        ring = turning_ring.from_stacks(reversal("01" * (size // 2)))
        ran = turning_ring.run_system(turning_ring.lower(ring, "$#_"), 10**8)
        assert ran
        cost.append(ran[1])
    assert all(more < 2**6 * less for less, more in pairwise(cost))


def test_skipping_zeros_reads_the_same_bits_as_the_definition() -> None:
    """One state goes on at a 0, and doubles the ring at a 1."""
    one: State = ("one",)
    two: State = ("two",)
    halt: State = ("halt",)
    rules = {(one, cell): (cell, one) for cell in CELLS}
    rules |= {(two, cell): (cell, halt) for cell in CELLS}
    rules[one, "1"] = "0", two
    system = turning_ring.lower(Ring(rules, {two}, one, halt), "0_$1#")
    ran = turning_ring.run_system(system, 10**5)
    assert ran
    cells = "".join(str(symbol[-1]) for symbol in ran[0])
    assert cells == "#0___$_0_"
    productions, word = system.text()
    read = read_bits(productions, word, 10**6)
    assert read is not None
    assert len(read) == ran[1]
    ends = "".join(system.text_of(ran[0]))
    assert read.endswith(ends)


def test_lists_that_lose_their_middle_hold_the_ring() -> None:
    for machine, expected in _cases(60):
        lists = middle_queues.padded(middle_queues.START)
        lowered = middle_queues.lower(turning_ring.from_stacks(machine))
        assert middle_queues.simulate(lowered, lists, 10**7) is not None
        held = [middle_queues.ring(items) for items in lists]
        (cells,) = (cells for cells in held if MIDDLE in cells)
        assert turning_ring.stacks(cells + END) == expected, machine
