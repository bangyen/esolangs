"""Machines with two stacks as cyclic tag systems, in polynomial time.

Between them is a *turning ring*: a machine whose tape is a ring, and each step reads a
cell, writes it and moves right.  The ring has ``2^k + 1`` cells.

A symbol of the word is one 1 among 0s.  The place of the 1 names the symbol, and the
length moves the phase, the place in the list of productions, by an amount that only
depends on the symbol.  So the phase is a parity and a state, and a production can
depend on both.

The cell just written leads the word and has the state.  All others are candidates
to be the next one.  On each pass every second candidate drops out, from the second
on.  When one is left the leader finds the parity odd.  The one that drops out last is
the next cell.  The leader then puts the state in the phase for one pass, and the cell
acts on it.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass

from tests.support.counter_machine import Machine

BLANK, MIDDLE, END = "_", "#", "$"
BITS = ("0", "1")
#: A bit that was just put in, from which a full ring is told.
MARKED = {"0": "o", "1": "i"}
PLAIN = {mark: bit for bit, mark in MARKED.items()}
CELLS = (BLANK, MIDDLE, END, *BITS, *PLAIN)

type State = tuple[object, ...]
type Symbol = tuple[object, ...]


@dataclass
class Ring:
    """Rules from a state and a cell to what is written and the next state.

    A step from a state in ``doubling`` also puts a blank after each other cell.
    """

    rules: dict[tuple[State, str], tuple[str, State]]
    doubling: set[State]
    first: State
    halt: State


def from_stacks(machine: Machine) -> Ring:
    """Return the ring machine: ``$``, a stack, ``#``, the other from its top."""
    rules: dict[tuple[State, str], tuple[str, State]] = {}
    doubling: set[State] = set()
    for at, (op, arg, *to) in enumerate(machine):
        start: State = (at,)

        def skip(state: State) -> None:
            for cell in CELLS:
                rules.setdefault((state, cell), (cell, state))

        if op == "push":
            bit, clean = str(to[1]), (at, "clean")
            if arg:
                rules[start, MIDDLE] = MIDDLE, (at, "put")
                rules[(at, "put"), BLANK] = bit, (to[0],)
                for cell in (*BITS, END):
                    rules[(at, "put"), cell] = MARKED[bit], (at, "carry", cell)
            else:
                rules[start, MIDDLE] = MARKED[bit], (at, "carry", MIDDLE)
            for held in (*BITS, MIDDLE, END):
                carry: State = (at, "carry", held)
                rules[carry, BLANK] = held, clean
                for cell in (*BITS, MIDDLE, END):
                    rules[carry, cell] = held, (at, "carry", cell)
                # All the way round without a blank.
                double: State = (at, "double")
                rules[carry, MARKED[bit]] = held, double
                doubling.add(double)
                for cell in (*BITS, MIDDLE, END):
                    rules[double, cell] = MARKED[bit], (at, "carry", cell)
            rules[clean, MARKED[bit]] = bit, (to[0],)
            skip(clean)
        elif arg:
            rules[start, MIDDLE] = MIDDLE, (at, "take")
            rules[(at, "take"), BLANK] = BLANK, (at, "take")
            rules[(at, "take"), "1"] = BLANK, (to[0],)
            rules[(at, "take"), "0"] = BLANK, (to[1],)
            rules[(at, "take"), END] = END, (to[2],)
        else:
            # Each bit moves on to the place of the next, so the last is in hand.
            rules[start, END] = END, (at, "hold", "")
            for held, go in (("1", to[0]), ("0", to[1]), ("", to[2])):
                hold: State = (at, "hold", held)
                rules[hold, BLANK] = BLANK, hold
                rules[hold, MIDDLE] = MIDDLE, (go,)
                for cell in BITS:
                    rules[hold, cell] = held or BLANK, (at, "hold", cell)
        skip(start)
    return Ring(rules, doubling, (0,), (len(machine),))


def run_ring(ring: Ring, cells: str, cap: int) -> tuple[str, int] | None:
    """Return the final cells from the one last written, and the steps taken."""
    state, word = ring.first, deque(cells)
    for step in range(cap):
        if state == ring.halt:
            return "".join(word), step
        doubles = state in ring.doubling
        cell, state = ring.rules[state, word[1]]
        last = word.popleft()
        word.popleft()
        others = [*word, last]
        if doubles:
            others = [part for other in others for part in (other, BLANK)]
        word = deque([cell, *others])
    return None


@dataclass
class System:
    """A cyclic tag system whose symbols have one 1 each."""

    #: Where the 1 is, and the length.
    codes: dict[Symbol, tuple[int, int]]
    #: What the production at a place appends, if it is anything.
    productions: dict[int, list[Symbol]]
    size: int
    word: list[Symbol]

    def text_of(self, symbols: Sequence[Symbol]) -> str:
        """Return the symbols as bits."""
        codes = (self.codes[symbol] for symbol in symbols)
        return "".join("0" * at + "1" + "0" * (size - 1 - at) for at, size in codes)

    def text(self) -> tuple[list[str], str]:
        """Return the productions and the word as bits."""
        rows = [self.text_of(self.productions.get(at, [])) for at in range(self.size)]
        return rows, self.text_of(self.word)


def lower(ring: Ring, cells: str) -> System:
    """Return the cyclic tag system for a ring whose first cell is the last written."""
    assert (len(cells) - 1).bit_count() == 1
    start: Symbol = ("lead", ring.first, cells[0])
    rules: dict[tuple[Symbol, int, State | None], list[Symbol]] = {}
    states = list(dict.fromkeys([ring.halt, *(state for state, _ in ring.rules)]))
    leads = dict.fromkeys(
        [(ring.first, cells[0]), *((to, cell) for cell, to in ring.rules.values())]
    )
    for cell in CELLS:
        rules[("in", cell), 0, None] = [("in", cell)]
        rules[("in", cell), 1, None] = [("last", cell)]
        for parity in (0, 1):
            rules[("last", cell), parity, None] = [("out", cell)]
            rules[("out", cell), parity, None] = [("out", cell)]
        for state in states[1:]:
            blank: list[Symbol] = [("in", BLANK)] if state in ring.doubling else []
            rules[("out", cell), 0, state] = [("in", cell), *blank]
            if (state, cell) in ring.rules:
                written, then = ring.rules[state, cell]
                rules[("last", cell), 0, state] = [("lead", then, written)]
    for state, cell in leads:
        rules[("lead", state, cell), 0, None] = [("lead", state, cell)]
        rules[("lead", state, cell), 1, None] = [("tell", state, cell)]
        if state != ring.halt:
            rules[("tell", state, cell), 0, None] = [("undo", state, cell)]
            blank = [("in", BLANK)] if state in ring.doubling else []
            rules[("undo", state, cell), 0, state] = [("in", cell), *blank]

    # The phase is a number modulo twice an odd one: a parity, and a state or none.
    odd = len(states) + 1 + len(states) % 2
    halts = [("tell", *lead) for lead in leads if lead[0] == ring.halt]
    symbols = list(dict.fromkeys([*(symbol for symbol, _, _ in rules), *halts]))
    width, size = len(symbols), 2 * odd * len(symbols)

    def phase(parity: int, state: State | None) -> int:
        number = 0 if state is None else states.index(state) + 1
        return number if number % 2 == parity else number + odd

    codes = {}
    for at, symbol in enumerate(symbols):
        kind, *about = symbol
        move = 0
        if kind == "in":
            move = odd
        elif kind in ("tell", "undo"):
            move = phase(0, about[0])  # type: ignore[arg-type]
            move = -move % (2 * odd) if kind == "undo" else move
        codes[symbol] = at, (move or 2 * odd) * width
    productions = {
        (phase(parity, state) * width + codes[symbol][0]) % size: made
        for (symbol, parity, state), made in rules.items()
    }
    return System(
        codes, productions, size, [start, *(("in", cell) for cell in cells[1:])]
    )


def run_system(system: System, cap: int) -> tuple[list[Symbol], int] | None:
    """Return the last symbols read and the bits read, once the word is empty.

    Bits that are 0 only count, so this goes from one 1 to the next.
    """
    queue, place, read = deque(system.word), 0, 0
    recent: deque[Symbol] = deque()
    for _ in range(cap):
        if not queue:
            return list(recent), read
        symbol = queue.popleft()
        if symbol[0] == "tell":
            recent.clear()
        recent.append(symbol)
        at, length = system.codes[symbol]
        queue.extend(system.productions.get((place + at) % system.size, ()))
        place, read = (place + length) % system.size, read + length
    return None


def stacks(cells: str) -> tuple[str, str]:
    """Return the two stacks, top last, of a ring read from any cell."""
    at = cells.index(END)
    plain = (cells[at + 1 :] + cells[:at]).replace(BLANK, "")
    first, second = plain.split(MIDDLE)
    return first, second[::-1]
