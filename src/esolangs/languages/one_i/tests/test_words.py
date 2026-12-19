"""The word lookup: its digit code, its longest word and its programs."""

import random

import pytest

import esolangs
from esolangs.languages.one_i import words
from esolangs.languages.one_i.interpreter import _Machine
from esolangs.languages.one_i.proof_formulas import execution_terms
from esolangs.runtime.io import ScriptedIO

State = tuple[words._Unit, words._Unit] | None


def _run(program: str, stdin: str = "") -> tuple[_Machine, int]:
    machine = _Machine(program, ScriptedIO(stdin))
    steps = 0
    while not machine.halted:
        machine.step()
        steps += 1
    return machine, steps


def test_numbers_push_their_digits() -> None:
    rng = random.Random(3)
    for digits in (1, 4, 8, 32):
        for _ in range(60):
            bias = rng.choice((0.1, 0.5, 0.9))
            real, imaginary = (
                "".join("01"[rng.random() < bias] for _ in range(digits))
                for _ in range(2)
            )
            if "1" not in real + imaginary:
                continue
            for lean in (1, -1):
                machine, _ = _run(words._number(real, imaginary, lean))
                assert list(machine.values) == [(int(real, 2), int(imaginary, 2))]


def _digit(state: State, rest: tuple[int, int], ahead: tuple[int, int]):
    """Replay one position of ``_number``: its state, remainders and cost."""
    left, cost = list(rest), 0
    first = 0 if state is None else state[0][0]
    for axis in (first, 1 - first):
        x = 16 * left[axis] + ahead[axis]
        digit = axis, -1 if x < 0 else 1
        turn = ""
        if state is not None:
            turn = "" if state[0][0] == axis else "i*"
            if words._turn(state, turn)[0] != digit:
                turn += "c"
        if abs(x) < 11 + len(turn):
            continue
        left[axis] -= digit[1]
        if state is None:
            state, cost = (digit, (1 - axis, 1)), 1
        else:
            state, cost = words._turn(state, turn), cost + len(turn) + 2
    return state, (left[0], left[1]), cost


def _advance(costs: dict, memo: dict, choices: tuple[int, ...]) -> dict:
    """Take every state one digit down, over every next pair of bits."""
    after: dict = {}
    for (state, rest, ahead), cost in costs.items():
        moved = tuple(2 * r + (a >> 3) for r, a in zip(rest, ahead, strict=True))
        for x in choices:
            for y in choices:
                window = ((ahead[0] & 7) * 2 + x, (ahead[1] & 7) * 2 + y)
                key = state, moved, window
                if key not in memo:
                    memo[key] = _digit(*key)
                new, left, price = memo[key]
                total = cost + price + 2 * (state is not None)
                at = new, left, window
                after[at] = max(after.get(at, -1), total)
    return after


@pytest.mark.medium
def test_no_word_is_longer_than_seven_a_digit() -> None:
    """Over all digit strings: 7H - 2 at H = 8, and 7 more a digit for good.

    Once every state's dearest prefix grows by exactly 7 from one digit to
    the next, induction carries it to any H; the last four digits and the
    closing turn add the same to each.
    """
    memo: dict = {}
    costs: dict = {}
    for a in range(16):
        for b in range(16):
            state, rest, cost = _digit(None, (0, 0), (a, b))
            costs[state, rest, (a, b)] = cost
    upright = (1, 1), (0, 1)

    def closed(costs: dict) -> int:
        for _ in range(4):
            costs = _advance(costs, memo, (0,))
        assert all(rest == (0, 0) for _, rest, _ in costs)
        return max(
            cost
            + next(len(t) for t in words._TURNS if words._turn(state, t) == upright)
            for (state, _, _), cost in costs.items()
            if state is not None
        )

    steady = 0
    for digits in range(4, 64):
        if digits in (8, 16, 32, 63):
            assert closed(costs) == 7 * digits - 2
        after = _advance(costs, memo, (0, 1))
        live = {k: v for k, v in costs.items() if k[0] is not None}
        if live.items() == {k: v - 7 for k, v in after.items() if k[0]}.items():
            steady += 1
        elif steady:
            pytest.fail(f"the growth changed again at {digits} digits")
        costs = after
    assert steady > 8


@pytest.mark.medium
@pytest.mark.parametrize("ignored", [(), (0,), (3, 4), (8,)])
def test_every_row_of_a_word_lookup(ignored: tuple[int, ...]) -> None:
    """Zero, one and repeated words and ignored reads; the longest run is E."""
    rng = random.Random(len(ignored))
    core = [rng.choice("01") for _ in range(64)] + ["1"] * 64
    core += ["0"] * 64 + ["1"] * 63 + ["0"]
    n = 8 + len(ignored)
    kept = [i for i in range(n) if i not in ignored]
    table = "".join(
        core[int("".join(f"{row:0{n}b}"[i] for i in kept), 2)] for row in range(1 << n)
    )
    gaps = [b - a - 1 for a, b in zip([-1, *kept], [*kept, n], strict=True)]
    for k in (6, 7):
        program = words.word_lookup("".join(core), gaps, k)
        longest = 0
        for row in range(0, 1 << n, 1 + 2 * len(ignored)):
            stdin = "\n".join(f"{row:0{n}b}") + "\n"
            machine, steps = _run(program, stdin)
            assert machine.io.getvalue().strip() == table[row]
            longest = max(longest, steps)
        if not ignored:
            assert longest == execution_terms(n, program)["E"]


def test_words_ship_from_seven_inputs() -> None:
    table = format(random.Random(1847).getrandbits(256), "0256b")
    source = esolangs.generate("1 + i", table).source
    assert "))[((" in source
    assert "))[((" not in esolangs.generate("1 + i", table[:64]).source
