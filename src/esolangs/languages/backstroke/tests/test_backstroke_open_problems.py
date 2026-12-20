"""The page's two open problems: docs/proofs/backstroke-open-problems.md."""

from __future__ import annotations

import random
from itertools import permutations

import pytest

from esolangs.languages.backstroke.interpreter import run
from esolangs.languages.backstroke.tests.block_writer import BLANK, TRUE
from esolangs.languages.backstroke.tests.universal import (
    ACT,
    COUNTERS,
    DOWN,
    HALT,
    TEST,
    TURN,
    Start,
    Token,
    block,
    compile_machine,
    load,
    simulate,
    unload,
)
from tests.interpreters.runner import native_runner
from tests.support import counter_machine

#: How many instructions the block, the tape and the program have to choose from.
_INSTRUCTIONS = 31


type _Effect = dict[int, int]


def _effect(instruction: str) -> _Effect:
    """Return what it brings to each place that changes, as offsets from it."""
    cells = instruction[1:-1].split()
    own = next(int(cell[1:-1]) for cell in cells if cell[0] == "(")
    moves = enumerate(int(cell.strip("()")) for cell in cells)
    return {new - own: old - own for new, old in moves if new != old}


def _step_through(cells: list[str]) -> list[str]:
    """Return the final cells; the interpreter copies each cell an instruction spans."""
    effects = {cell: _effect(cell) for cell in {*cells, BLANK}}
    at = 0
    while True:
        while at < 0 or not effects[cells[at]]:
            at += 1
            if at == len(cells):
                return cells
        effect = effects[cells[at]]
        if at + min(effect) < 0:
            more = -(at + min(effect))
            cells, at = [BLANK] * more + cells, at + more
        cells += [BLANK] * (at + max(effect) + 1 - len(cells))
        old = [cells[at + place] for place in effect.values()]
        for new, cell in zip(effect, old, strict=True):
            cells[at + new] = cell
        at += next((new for new, place in effect.items() if place == 0), 0) + 1
        if at == len(cells):
            return cells


def _random_program(rng: random.Random) -> tuple[list[Token], Start]:
    """Return tokens between two that turn, with all that a token can do."""
    size = rng.randint(COUNTERS, 2 * COUNTERS)
    flags = (TEST, ACT, DOWN, TURN)
    tokens = [
        frozenset(flag for flag in flags if rng.random() < 0.4) for _ in range(size)
    ]
    tokens[0] |= {TURN}
    tokens[-1] |= {TURN}
    counts = [rng.randint(0, 2) for _ in range(COUNTERS)]
    counts[HALT] = rng.choice([0, 2])
    first = rng.randrange(1, size - 1)
    return tokens, (first, rng.choice([1, -1]), rng.randrange(2), counts)


def _comes_back(tokens: list[Token], start: Start, rounds: int) -> bool:
    """Return whether the first token's counter is again what it was."""
    first, way, switch, counts = start
    counts, at = list(counts), first
    for now in range(rounds):
        counter = at % COUNTERS
        same = counter == first % COUNTERS and counts[counter] == start[3][counter]
        if now and same:
            return True
        if TEST in tokens[at]:
            switch ^= counts[counter] == 0
        if ACT in tokens[at] and switch:
            counts[counter] += -1 if DOWN in tokens[at] else 1
        way = -way if TURN in tokens[at] else way
        at += way
    return False


def test_the_block_has_one_finite_set_of_instructions() -> None:
    assert len({*block(), BLANK, TRUE}) == _INSTRUCTIONS


@pytest.mark.medium
def test_the_block_runs_the_tokens_on_its_tape() -> None:
    """The control is the counters as they were, which each run changes."""
    rng, code = random.Random(0), block()
    runs = 0
    while runs < 30:
        tokens, start = _random_program(rng)
        rounds = next((n for n in range(4, 40) if simulate(tokens, start, n)), None)
        if rounds is None or _comes_back(tokens, start, rounds):
            continue
        expected = simulate(tokens, start, rounds)
        if expected == start[3]:
            continue
        runs += 1
        cells = load(tokens, start, code)
        assert set(cells) <= {*code, BLANK, TRUE}
        assert unload(_step_through(cells), code) == expected, (tokens, start)


@pytest.mark.medium
def test_the_block_runs_a_whole_machine() -> None:
    tokens, start = compile_machine([], (1, 2))
    code = block()
    assert unload(_step_through(load(tokens, start, code)), code)[:2] == [1, 2]


@pytest.mark.medium
def test_the_interpreter_runs_the_block() -> None:
    code = block()
    turn, up = frozenset({TURN}), frozenset({ACT})
    tokens = [turn, *[frozenset[int]()] * (HALT - 1), up, turn]
    start = (1, 1, 1, [1, 0, 2, *[0] * (COUNTERS - 3)])
    tokens[1] = up
    final = native_runner(run)(" ".join(load(tokens, start, code))).strip()
    cells = [f"[{cell}]" for cell in final[1:-1].split("] [")]
    assert unload(cells, code) == simulate(tokens, start, 99)


def test_tokens_run_two_counter_machines() -> None:
    rng = random.Random(0)
    halted = 0
    for _ in range(200):
        size = rng.randint(0, 3)
        machine: counter_machine.Machine = [
            ("inc", rng.randrange(2), rng.randrange(size + 1))
            if rng.random() < 0.4
            else ("dec", rng.randrange(2), *rng.choices(range(size + 1), k=2))
            for _ in range(size)
        ]
        counts = (rng.randrange(4), rng.randrange(4))
        shown = counter_machine.simulate(counter_machine.reporting(machine), counts, 60)
        tokens, start = compile_machine(machine, counts)
        if counter_machine.simulate(machine, counts, 6) is None:
            if shown is None:
                assert simulate(tokens, start, 20_000) is None
            continue
        halted += 1
        final = simulate(tokens, start, 1_000_000)
        assert final is not None, (machine, counts)
        assert shown == "1" * final[0] + "0" + "1" * final[1], (machine, counts)
    assert halted > 80


def _dryland(program: str) -> int | None:
    """Return how many steps the program takes, or None if it ends in an error."""
    effects = [_effect(f"[{body}]") for body in program[1:-1].split("] [")]
    cells, at, steps = list(range(len(effects))), 0, 0
    while True:
        effect = effects[cells[at]]
        if effect and not 0 <= at + min(effect) <= at + max(effect) < len(cells):
            return None
        own = cells[at]
        moved = {at + new: cells[at + old] for new, old in effect.items()}
        cells = [moved.get(place, cell) for place, cell in enumerate(cells)]
        steps += 1
        at = cells.index(own) + 1
        if at == len(cells):
            return steps


def _longest(size: int) -> int:
    """Return the longest run, choosing what an instruction does when it first runs."""
    orders = list(permutations(range(size)))

    def go(
        cells: tuple[int, ...], at: int, steps: int, chosen: dict[int, _Effect]
    ) -> int:
        own = cells[at]
        if own not in chosen:
            return max(
                go(
                    cells,
                    at,
                    steps,
                    chosen
                    | {
                        own: {
                            new - at: old - at
                            for new, old in enumerate(order)
                            if new != old
                        }
                    },
                )
                for order in orders
            )
        effect = chosen[own]
        moved = {at + new: at + old for new, old in effect.items()}
        if moved and (min(moved) < 0 or max(moved) >= size):
            return 0
        cells = tuple(cells[moved.get(place, place)] for place in range(size))
        at = cells.index(own) + 1
        return steps + 1 if at == size else go(cells, at, steps + 1, chosen)

    return go(tuple(range(size)), 0, 0, {})


def test_longest_dryland_runs_up_to_four_instructions() -> None:
    assert [_longest(size) for size in (1, 2, 3, 4)] == [1, 3, 7, 15]


@pytest.mark.parametrize(
    ("steps", "program"),
    [
        (33, "[(0)] [(1) 0] [1 (2) 0] [2 (3) 1 0] [1 (4) 3 2 0]"),
        (104, "[(0)] [(1) 0] [1 (2) 0] [3 (2) 0 1] [5 2 (3) 1 0 4] [4 (2) 1 0 3]"),
        (
            185,
            "[(0)] [(1) 0] [(0)] [(2) 1 0] [5 0 (4) 3 1 2] [4 0 2 (3) 1] [(3) 2 0 1]",
        ),
        (
            508,
            "[(0)] [(1) 0 2 6 4 3 5] [(1) 3 4 0 2] [(1) 0] "
            "[1 (2) 0] [(1) 2 3 0] [(1) 0] [1 (2) 3 0]",
        ),
    ],
)
def test_long_dryland_runs(steps: int, program: str) -> None:
    assert _dryland(program) == steps
