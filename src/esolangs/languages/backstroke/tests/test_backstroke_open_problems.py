"""The page's two open problems: docs/proofs/backstroke-open-problems.md."""

from __future__ import annotations

import random
from itertools import permutations

import pytest

from esolangs.languages.backstroke.interpreter import run
from esolangs.languages.backstroke.tests.block_writer import BLANK, TRUE
from esolangs.languages.backstroke.tests.universal import (
    CLOSING,
    COUNTERS,
    Token,
    block,
    compile_tokens,
    load,
    simulate,
    unload,
)
from tests.interpreters.runner import native_runner
from tests.support import counter_machine

#: How many instructions the block, the tape and the program have to choose from.
_INSTRUCTIONS = 870


type _Effect = dict[int, int]


def _effect(instruction: str) -> _Effect:
    """Return what it brings to each place that changes, as offsets from it."""
    cells = instruction[1:-1].split()
    own = next(int(cell[1:-1]) for cell in cells if cell[0] == "(")
    moves = enumerate(int(cell.strip("()")) for cell in cells)
    return {new - own: old - own for new, old in moves if new != old}


def _step_through(cells: list[str]) -> list[str]:
    """Return the final cells; the interpreter copies each cell an instruction spans."""
    effects = {cell: _effect(cell) for cell in cells}
    live = sum(bool(effects[cell]) for cell in cells)
    at = 0
    while live:
        while at < 0 or not effects[cells[at]]:
            at += 1
        effect = effects[cells[at]]
        if at + min(effect) < 0:
            more = -(at + min(effect))
            cells, at = [BLANK] * more + cells, at + more
        cells += [BLANK] * (at + max(effect) + 1 - len(cells))
        old = [cells[at + place] for place in effect.values()]
        for new, cell in zip(effect, old, strict=True):
            cells[at + new] = cell
        at += next((new for new, place in effect.items() if place == 0), 0) + 1
        live = any(effects[cell] for cell in cells[at:])
    return cells


def _on_block(tokens: list[Token], counts: list[int], code: list[str]) -> list[int]:
    cells = load(tokens, counts, code)
    assert set(cells) <= {*code, BLANK, TRUE}
    return unload(_step_through(cells), code)


def _random_tokens(rng: random.Random, depth: int = 0) -> list[Token]:
    tokens: list[Token] = []
    for _ in range(rng.randint(1, 3)):
        kind = rng.choice(["inc", "inc", "dec", "(", "{", "["][: 6 if depth < 2 else 3])
        counter = rng.randrange(COUNTERS)
        tokens.append((kind, counter))
        if kind in CLOSING:
            tokens += [*_random_tokens(rng, depth + 1), (CLOSING[kind], counter)]
    return tokens


def test_the_block_has_one_finite_set_of_instructions() -> None:
    assert len({*block(), BLANK, TRUE}) == _INSTRUCTIONS


@pytest.mark.medium
def test_the_block_runs_the_tokens_on_its_tape() -> None:
    """The control is the counters as they were, which each run changes."""
    rng, code = random.Random(0), block()
    # Moves counter 0 into counter 1, with a round for each.
    loop: list[Token] = [("nop", None), ("(", 1), ("dec", 0), ("inc", 1)]
    loop += [("inc", 2), ("dec", 1), (")", 1), ("halt", None)]
    assert _on_block(loop, [2, 0, 0, 0, 0, 0], code) == [1, 0, 1, 0, 0, 0]
    kinds: set[str] = set()
    runs = 0
    while runs < 12 or not kinds >= {*"({[", "inc", "dec"}:
        tokens = [("nop", None), *_random_tokens(rng), ("halt", None)]
        counts = [rng.choice([0, 0, 1, 2]) for _ in range(COUNTERS)]
        expected = simulate(tokens, counts, 40)
        if expected is None or expected == counts:
            continue
        runs += 1
        kinds |= {kind for kind, _ in tokens}
        assert _on_block(tokens, counts, code) == expected, (tokens, counts)


@pytest.mark.medium
def test_the_interpreter_runs_the_block() -> None:
    code = block()
    cells = load([("nop", None), ("inc", 0), ("halt", None)], [0] * COUNTERS, code)
    final = native_runner(run)(" ".join(cells)).strip()
    assert unload([f"[{cell}]" for cell in final[1:-1].split("] [")], code)[0] == 1
    assert final in " ".join(_step_through(cells))


def test_a_machine_with_no_states_halts() -> None:
    start = [1, 2, 0, 0, 0, 0]
    assert simulate(compile_tokens([]), start, 100) == start


def test_tokens_run_two_counter_machines() -> None:
    rng = random.Random(0)
    halted = 0
    for _ in range(600):
        size = rng.randint(1, 4)
        machine: counter_machine.Machine = [
            ("inc", rng.randrange(2), rng.randrange(size + 1))
            if rng.random() < 0.4
            else ("dec", rng.randrange(2), *rng.choices(range(size + 1), k=2))
            for _ in range(size)
        ]
        start = (rng.randrange(4), rng.randrange(4))
        shown = counter_machine.simulate(counter_machine.reporting(machine), start, 60)
        if counter_machine.simulate(machine, start, 12) is None:
            continue
        halted += 1
        counts = simulate(compile_tokens(machine), [*start, 0, 0, 0, 0], 300_000)
        assert counts is not None, (machine, start)
        assert shown == "1" * counts[0] + "0" + "1" * counts[1], (machine, start)
        assert counts[2] == counts[3] == counts[5] == 0
    assert halted > 200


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
