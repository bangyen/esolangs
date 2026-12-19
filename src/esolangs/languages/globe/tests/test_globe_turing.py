"""Turing machines in Globe with a logarithmic slowdown: docs/proofs/globe-turing.md."""

from __future__ import annotations

import random
from collections.abc import Sequence

from esolangs.languages.globe.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO

#: From a state and the symbol read, the next state, the symbol written and the
#: move, 1 or -1.  A pair with no rule halts.  Symbol 0 is blank.
type _Rules = dict[tuple[int, int], tuple[int, int, int]]
#: A cell: what it holds, whether the head is there, whether it is marked.
type _Cell = tuple[int, bool, bool]
#: A symbol is a cell or one of the counter's, still counted or dropped.
type _Symbol = _Cell | str
type _State = tuple[str | int, ...]

_ON, _OFF = "on", "off"
_HALT: _State = ("halt",)

#: What the cells at the two ends hold.
_LEFT, _RIGHT = -1, -2


class _Writer:
    """Collect Globe rules, naming states and symbols as they are met."""

    def __init__(self, letters: int) -> None:
        self.rules: list[str] = []
        self.states: dict[_State, str] = {_HALT: "$"}
        self.symbols: dict[_Symbol, str] = {}
        self.contents = [*range(letters), _LEFT, _RIGHT]
        self.cells: list[_Cell] = [
            (held, head, marked)
            for held in self.contents
            for head in (False, True)
            for marked in (False, True)
        ]

    def state(self, state: _State) -> str:
        return self.states.setdefault(state, "S" + _digits(len(self.states)))

    def text(self, symbols: Sequence[_Symbol]) -> str:
        return "".join(
            self.symbols.setdefault(symbol, "c" + _digits(len(self.symbols)))
            for symbol in symbols
        )

    def go(self, state: _State, even: _State, odd: _State | None = None) -> None:
        """Give the next state after an even and an odd total."""
        for parity, then in enumerate((even, odd or even)):
            self.rules.append(f"{self.state(state)}{parity}:{self.state(then)}")

    def turn(
        self,
        state: _State,
        old: _Symbol,
        even: Sequence[_Symbol],
        odd: Sequence[_Symbol] | None = None,
        *,
        counts: bool = False,
    ) -> None:
        """Give ``old``'s replacement after an even and an odd count."""
        for parity, new in enumerate((even, even if odd is None else odd)):
            self.rules.append(
                f"{self.state(state)}{parity}{self.text([old])}"
                f":{self.text(new)}@{int(counts)}"
            )

    def halve(self, state: _State, old: _Symbol, off: _Symbol, keep: int = 0) -> None:
        """Drop every other ``old``: keep those after a count of parity ``keep``."""
        news = ([old], [off]) if keep == 0 else ([off], [old])
        self.turn(state, old, *news, counts=True)


def _digits(number: int) -> str:
    return str(number).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def compile_turing(
    rules: _Rules, states: int, letters: int, tape: list[int]
) -> tuple[str, dict[str, _Symbol]]:
    """Return a Globe program for the machine, and what its symbols stand for.

    The machine starts in state 0 on the first cell of ``tape``.
    """
    w = _Writer(letters)

    def clock(state: _State, again: _State, done: _State) -> None:
        """Halve the counter: its total is odd only when one symbol is left."""
        w.halve(state, _ON, _OFF)
        w.go(state, again, done)

    def drop(state: _State, keep: int, then: _State) -> None:
        """Unmark every other marked cell."""
        for held, head, marked in w.cells:
            if marked:
                w.halve(state, (held, head, True), (held, head, False), keep)
        w.go(state, then)

    def act(q: int, held: int) -> None:
        here, under = ("act", q, held), (held, True, False)
        rest = [cell for cell in w.cells if cell == (*cell[:1], False, False)]
        if held < 0:
            # Put a blank under the head inside this end, and mark every cell.
            pair: list[_Symbol] = [(held, False, True), (0, True, True)]
            w.turn(here, under, pair if held == _LEFT else pair[::-1])
            for cell in rest:
                w.turn(here, cell, [(cell[0], False, True)])
            w.go(here, ("grow", q))
        elif (q, held) not in rules:
            w.go(here, _HALT)
        else:
            # Write, and mark the cells on the side the head moves to.
            to, write, move = rules[q, held]
            w.turn(here, under, [(write, False, False)], counts=True)
            for cell in rest:
                sides = [[cell], [(cell[0], False, True)]][::move]
                w.turn(here, cell, *sides)
            w.go(here, ("right" if move == 1 else "left", to))

    for q in range(states):
        # Ask for each thing the head's cell may hold but the last.
        *asked, last = w.contents
        for i, held in enumerate(asked):
            here = ("read", q, i)
            w.turn(here, (held, True, False), [(held, True, False)], counts=True)
            other = ("read", q, i + 1) if i + 1 < len(asked) else ("act", q, last)
            w.go(here, other, ("act", q, held))
        for held in w.contents:
            act(q, held)

        # Find the first marked cell.
        drop(("right", q), 0, ("right clock", q))
        clock(("right clock", q), ("right", q), ("settle", q))

        # Find the last: count first, as it comes after an even count iff the
        # total is odd.
        for cell in w.cells:
            if cell[2]:
                w.turn(("left", q), cell, [cell], counts=True)
        w.go(("left", q), ("left even", q), ("left odd", q))
        drop(("left even", q), 1, ("left clock", q))
        drop(("left odd", q), 0, ("left clock", q))
        clock(("left clock", q), ("left", q), ("settle", q))

        for held in w.contents:
            w.turn(("settle", q), (held, False, True), [(held, True, False)])
        w.turn(("settle", q), _OFF, [_ON])
        w.go(("settle", q), ("read", q, 0))

        # Halve the number of cells, rounding down, as often as the counter's.
        # One is left iff there are as many cells as twice the counter.
        drop(("grow", q), 1, ("grow clock", q))
        clock(("grow clock", q), ("grow", q), ("compare", q))
        for held, head, marked in w.cells:
            if marked:
                w.turn(
                    ("compare", q),
                    (held, head, True),
                    [(held, head, False)],
                    counts=True,
                )
        w.go(("compare", q), ("same", q), ("double", q))
        for name, size in (("same", 1), ("double", 2)):
            for old in (_ON, _OFF):
                w.turn((name, q), old, [_ON] * size)
            w.go((name, q), ("act", q, 0))

    row = [_LEFT, *tape, _RIGHT]
    string: list[_Symbol] = [(held, at == 1, False) for at, held in enumerate(row)]
    string += [_ON] * (1 << len(row).bit_length() - 1)
    header = f"{w.text(string)} {w.state(('read', 0, 0))}"
    names = {name: symbol for symbol, name in w.symbols.items()}
    return "\n".join([header, *w.rules]), names


def _simulate(
    rules: _Rules, tape: list[int], cap: int
) -> tuple[list[int], int, int] | None:
    """Return the final tape, the head's place and the steps, or None at ``cap``."""
    cells, at, state = list(tape), 0, 0
    for step in range(cap):
        if (state, cells[at]) not in rules:
            return cells, at, step
        state, cells[at], move = rules[state, cells[at]]
        at += move
        if at < 0:
            cells.insert(0, 0)
            at = 0
        elif at == len(cells):
            cells.append(0)
    return None


def _run(code: str, names: dict[str, _Symbol]) -> tuple[list[int], int, int, int]:
    """Return the final tape, the head's place, Globe's steps and longest string."""
    machine = _Machine(code, ScriptedIO())
    steps = longest = 0
    while not machine.halted:
        longest = max(longest, len(machine.state[1]))
        machine.step()
        steps += 1
    symbols = [names[machine.names[symbol]] for symbol in machine.state[1]]
    cells = [symbol for symbol in symbols if isinstance(symbol, tuple)][1:-1]
    [head] = [at for at, (_, here, _) in enumerate(cells) if here]
    return [held for held, _, _ in cells], head, steps, longest


def _bound(steps: int, cells: int, letters: int) -> int:
    """Return the proof's bound on Globe's steps, ``cells`` counting the two ends."""
    return (steps + 1) * (5 * cells.bit_length() + letters + 6)


def _random(rng: random.Random) -> tuple[_Rules, int, int, list[int]]:
    states, letters = rng.randint(2, 4), rng.randint(2, 3)
    rules = {
        (q, held): (rng.randrange(states), rng.randrange(letters), rng.choice((-1, 1)))
        for q in range(states)
        for held in range(letters)
        if rng.random() < 0.85
    }
    tape = [rng.randrange(letters) for _ in range(rng.randint(1, 6))]
    return rules, states, letters, tape


def test_compiled_turing_machines_agree_within_the_bound() -> None:
    rng = random.Random(0)
    ran = moved = 0
    for _ in range(800):
        rules, states, letters, tape = _random(rng)
        expected = _simulate(rules, tape, 100)
        if expected is None or expected[2] < 5:
            continue
        ran += 1
        cells, head, taken = expected
        got = _run(*compile_turing(rules, states, letters, tape))
        assert got[:2] == (cells, head), (rules, tape)
        assert got[2] <= _bound(taken, len(cells) + 2, letters)
        assert got[3] <= 2 * (len(cells) + 2)
        moved += cells != tape
    assert ran > 20
    assert moved > 20


def _sweeper(sweeps: int) -> _Rules:
    """Cross a row of 1s back and forth, adding one at the end of each sweep."""
    rules: _Rules = {}
    for q in range(sweeps):
        move = -1 if q % 2 else 1
        rules |= {(q, 1): (q, 1, move), (q, 0): (q + 1, 1, -move)}
    return rules


def test_a_growing_tape_stays_within_the_bound() -> None:
    sweeps = 20
    rules = _sweeper(sweeps)
    expected = _simulate(rules, [1], 10_000)
    assert expected is not None
    cells, head, taken = expected
    assert cells == [1] * (sweeps + 1)
    got = _run(*compile_turing(rules, sweeps + 1, 2, [1]))
    assert got[:2] == (cells, head)
    assert got[2] <= _bound(taken, len(cells) + 2, 2)
