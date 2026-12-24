"""How many stacks StackFlow needs: docs/proofs/stackflow-stacks.md."""

from __future__ import annotations

import itertools
import math
import random

import pytest

from esolangs.languages.stackflow.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

type _Rules = dict[int, dict[str, str]]


def _program(rules: _Rules, held: dict[int, list[str]]) -> str:
    blocks = []
    for number, symbols in held.items():
        row = " ".join(f"`{symbol}`" for symbol in symbols)
        blocks += [f"Stack {number}\n-------", f"Initial contents: {row}", "Rules:"]
        blocks.append("\n".join(f"* `{s}`: {r}" for s, r in rules[number].items()))
    return "\n\n".join(blocks)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: stacks 2 and 3 are the counters, and 4 prints.

    Stack 1 has the state on top of what is left over.  No rule may push onto the
    stack that it pops, so ``pass`` and ``add 1`` are there to be popped instead.
    """
    states: list[tuple[str, str, int, list[str]]] = []
    for nth, (kind, which, *goes) in enumerate(machine):
        names = list(map(str, goes))
        if kind == "pop":
            # A bit lies under a 1, and is a 1 or a ``0``, which goes when read.
            states.append((str(nth), "dec", which, [f"{nth}b", names[2]]))
            states.append((f"{nth}b", "dec", which, names[:2]))
        elif kind == "push":
            states.append((str(nth), f"add {names[1]}", which, [f"{nth}b"]))
            states.append((f"{nth}b", "add 1", which, names[:1]))
        else:
            states.append((str(nth), "add 1" if kind == "inc" else kind, which, names))
    rules: _Rules = {
        1: {"end": "halt", f"s{len(machine)}": "halt"},
        2: {},
        3: {},
        4: {"end": "halt", "0": "halt", "1": "halt"},
    }
    for read, other in ((2, 3), (3, 2)):
        rules[read] = {
            "1": f"push `1 on {read}` on 1; pop {other}",
            "end": f"push `end` on {read}; push `0 on {read}` on 1; pop {other}",
            "pass": "pop 1",
            "add 1": f"push `1` on {read}; pop 1",
            "add 0": f"push `0` on {read}; pop 1",
            "0": f"push `0 on {read}` on 1; pop {other}",
        }
        rules[1] |= {f"0 on {read}": f"pop {read}", f"1 on {read}": f"pop {other}"}
    for state, op, arg, to in states:
        # An increment reads the counter that it does not change.
        read = 3 - arg if op[:3] == "add" else 2 + arg if op == "dec" else 2
        other = 5 - read
        prints = f"push `{arg}` on 4; " if op == "out" else ""
        adds = f"push `{op[-1]}` on {other}; " if op[:3] == "add" else ""
        after = to[1 if op == "dec" else 0]
        rules[1] |= {
            f"s{state}": f"{prints}push `one {state}` on 1; "
            f"push `split {state}` on {other}; pop {read}",
            f"zero {state}": f"{adds}push `s{after}` on 1; pop {read}",
            f"one {state}": f"push `was one {state}` on {other}; pop {read}",
        }
        rules[read][f"left {state}"] = (
            f"push `pass` on {read}; push `zero {state}` on 1; pop {other}"
        )
        rules[other] |= {
            f"split {state}": f"push `left {state}` on {read}; "
            f"push `right` on {other}; pop 1",
            "right": "pop 1",
        }
        if op == "dec":
            rules[other][f"was one {state}"] = f"push `s{to[0]}` on 1; pop {read}"
        else:
            spare = op if op[:3] == "add" else "pass"
            rules[other][f"was one {state}"] = (
                f"push `{spare}` on {other}; push `restore {state}` on 1; pop {read}"
            )
            rules[1][f"restore {state}"] = (
                f"push `1` on {read}; push `s{to[0]}` on 1; pop {other}"
            )
    held = {
        1: ["end", "s0"],
        2: ["end", *["1"] * start[0]],
        3: ["end", *["1"] * start[1]],
        4: ["end"],
    }
    return _program(rules, held)


def _run(code: str) -> str:
    return native_runner(run)(code).replace("\n", "")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("StackFlow", compile_machine)


def _random_program(rng: random.Random, stacks: int) -> str:
    """Return a program of rules that the syntax allows, with four symbols a stack."""
    numbers = range(1, stacks + 1)
    rules: _Rules = {}
    for number in numbers:
        rules[number] = {}
        for symbol in "eabc":
            others = [n for n in numbers if symbol != "e" or n != number]
            target = rng.choice(others)
            pushes = [
                f"push `{rng.choice('abc')}` on {n}; "
                for n in numbers
                if n != target and rng.random() < 0.7 and (symbol, n) != ("e", number)
            ]
            if symbol == "e":
                pushes.append(f"push `e` on {number}; ")
            rules[number][symbol] = "".join(pushes) + f"pop {target}"
        if rng.random() < 0.5:
            rules[number]["c"] = "halt"
    return _program(rules, {n: ["e", *rng.choices("abc", k=3)] for n in numbers})


def _grows(code: str, steps: int) -> tuple[bool, bool]:
    """Return whether the stacks ever hold more symbols, and whether the run ended."""
    machine = _Machine(code, ScriptedIO())
    grown, size, seen = False, sum(map(len, machine._view()[0])), set()
    for _ in range(steps):
        machine.step()
        view = machine._view()
        if machine.halted or view in seen:
            return grown, True
        seen.add(view)
        now = sum(map(len, view[0]))
        grown |= now > size
        size = now
    return grown, False


#: Rules the syntax does not allow: the symbol for each stack, and the one to pop.
type _Loose = dict[tuple[int, str], tuple[tuple[str, str], int] | None]


def _loose_rules(rng: random.Random) -> _Loose:
    rules: _Loose = {}
    for stack, symbol in itertools.product((0, 1), "eabc"):
        pushes = [rng.choice(["", "", *"abc"]) for _ in range(2)]
        if symbol == "e":
            pushes[stack] = "e"
        halts = symbol != "e" and rng.random() < 0.15
        rules[stack, symbol] = (
            None if halts else ((pushes[0], pushes[1]), rng.randrange(2))
        )
    return rules


def _loose_run(rules: _Loose, words: tuple[str, str]) -> tuple[bool, list[list[str]]]:
    """Return whether the run halts soon, and what each stack's turns leave on it."""
    stacks = [[(symbol, n) for symbol in word] for n, word in enumerate(words)]
    left: list[list[str]] = [[], []]
    pop = turn = 0
    for _ in range(300):
        symbol, colour = stacks[pop].pop()
        if colour != turn:
            stacks[pop].append((symbol, colour))
            # A turn ends, and no symbol is on the other one's stack.
            assert all(c == n for n in (0, 1) for _, c in stacks[n])
            left[turn].append("".join(s for s, _ in stacks[turn]))
            stacks[pop].pop()
            turn = colour
        rule = rules[pop, symbol]
        if rule is None:
            return True, left
        pushes, pop = rule
        for stack, pushed in zip(stacks, pushes, strict=True):
            if pushed:
                stack.append((pushed, colour))
    return False, left


def test_two_stacks_with_loose_rules_cannot_compare() -> None:
    """The control is three stacks, which halt iff two numbers are equal."""
    rng = random.Random(0)
    crossed = ([True, False, False, True], [False, True, True, False])
    mixed = shared = 0
    for _ in range(3000):
        rules = _loose_rules(rng)
        us, vs = (
            ["e" + "".join(rng.choices("abc", k=rng.randint(0, 5))) for _ in range(2)]
            for _ in range(2)
        )
        runs = [_loose_run(rules, (u, v)) for u in us for v in vs]
        halts = [halted for halted, _ in runs]
        assert halts not in crossed
        mixed += len(set(halts)) > 1
        # The same first word leaves the same words, whatever the other one is.
        for stack, one, two in ((0, 0, 1), (0, 2, 3), (1, 0, 2), (1, 1, 3)):
            pairs = list(zip(runs[one][1][stack], runs[two][1][stack], strict=False))
            assert all(a == b for a, b in pairs)
            shared += len(pairs) > 1
    assert mixed > 200
    assert shared > 200
    equal: Machine = [("dec", 0, 1, 2), ("dec", 1, 0, 3), ("dec", 1, 3, 4)]
    equal.append(("inc", 0, 3))
    halts = []
    for start in itertools.product((0, 1), repeat=2):
        machine = _Machine(compile_machine(equal, start), ScriptedIO())
        for _ in range(3000):
            machine.step()
            if machine.halted:
                break
        halts.append(machine.halted)
    assert halts == crossed[0]


#: What to push on each stack, bottom first, and the one to pop; None halts.
type _Free = dict[tuple[int, str], tuple[str, str, int] | None]
#: "dies", "halts", or the most times the token leaves on each side.
type _Fate = str | tuple[float, float]


def _free_rules(rng: random.Random, most: int) -> _Free:
    rules: _Free = {}
    for side, symbol in itertools.product((0, 1), "eabcd"):
        words = ["".join(rng.choices("abcd", k=rng.randint(0, most))) for _ in "lr"]
        if symbol == "e":
            words[side] = "e" + words[side]
        halts = symbol != "e" and rng.random() < 0.12
        rules[side, symbol] = None if halts else (words[0], words[1], rng.randrange(2))
    return rules


def _free_run(rules: _Free, words: tuple[str, str], steps: int) -> bool:
    """Return whether the program halts within ``steps``."""
    stacks, pop = [list(word) for word in words], 0
    for _ in range(steps):
        rule = rules[pop, stacks[pop].pop()]
        if rule is None:
            return True
        stacks[0] += rule[0]
        stacks[1] += rule[1]
        pop = rule[2]
    return False


class _Line:
    """A row of boxes, the token sent back wherever it leaves the row."""

    def __init__(self, rules: _Free, rule: tuple[str, str, int]) -> None:
        left, right, self.side = rule
        self.rules = rules
        self.boxes = [(0, s) for s in left] + [(1, s) for s in reversed(right)]
        last = len(self.boxes) - 1
        self.stacks = [
            [(symbol, nth) for nth, symbol in enumerate(left)],
            [(symbol, last - nth) for nth, symbol in enumerate(right)],
        ]
        self.left_box = [[0, 0] for _ in self.boxes]
        self.left_row = [0, 0]
        #: The box that the token is in, or a half if it is between two.
        self.at = len(left) - 0.5
        self.end = ""

    def step(self) -> None:
        """Pop one symbol."""
        if not any(self.stacks):
            self.end = "dies"
            return
        side = self.side
        box = self.stacks[side][-1][1] if self.stacks[side] else None
        if box != self.at and self.at % 1 == 0:
            self.left_box[int(self.at)][side] += 1
        if box is None:
            self.left_row[side] += 1
            self.at = len(self.boxes) - 0.5 if side else -0.5
            self.side = 1 - side
            return
        symbol, _ = self.stacks[side].pop()
        self.at = box
        rule = self.rules[side, symbol]
        if rule is None:
            self.end = "halts"
            return
        for stack, word in zip(self.stacks, rule[:2], strict=True):
            stack += [(pushed, box) for pushed in word]
        self.side = rule[2]


def _guess(rules: _Free, steps: int) -> dict[tuple[int, str], _Fate]:
    """Return a table from short runs: a count that still grows has no bound."""
    table: dict[tuple[int, str], _Fate] = {}
    for key, rule in rules.items():
        if rule is None:
            table[key] = "halts"
            continue
        line = _Line(rules, rule)
        half = [0, 0]
        for step in range(steps):
            if step == steps // 2:
                half = list(line.left_row)
            line.step()
            if line.end:
                break
        left, right = (
            now if now == then else math.inf
            for now, then in zip(line.left_row, half, strict=True)
        )
        table[key] = line.end or (left, right)
    return table


def _passes(
    line: _Line,
    table: dict[tuple[int, str], _Fate],
    bounds: tuple[float, float],
    steps: int,
    *,
    walled: bool = True,
) -> bool:
    """Return whether the row comes to every wall it needs.

    ``walled`` False is the control: a box that halts goes without one.
    """
    fates = [table[key] for key in line.boxes]
    lasting = [
        (nth, fate) for nth, fate in enumerate(fates) if not isinstance(fate, str)
    ]
    if not lasting:
        return False
    sides = {side for side in (0, 1) if bounds[side] < math.inf}
    halting = {nth for nth, fate in enumerate(fates) if fate == "halts" and walled}
    for _ in range(steps):
        if not sides and not halting:
            return True
        if line.end or any(n > b for n, b in zip(line.left_row, bounds, strict=True)):
            return False
        left = [n for n, f in lasting if n <= line.at and line.left_box[n][0] >= f[0]]
        right = [n for n, f in lasting if n >= line.at and line.left_box[n][1] >= f[1]]
        if left:
            sides.discard(0)
            halting = {nth for nth in halting if nth > left[-1]}
        if right:
            sides.discard(1)
            halting = {nth for nth in halting if nth < right[0]}
        line.step()
    return False


def _decide(
    rules: _Free, words: tuple[str, str], steps: int, *, walled: bool = True
) -> bool | None:
    """Return whether the program halts, or None if ``steps`` do not settle it."""
    if _free_run(rules, words, steps):
        return True
    table = _guess(rules, steps)
    used: set[tuple[int, str]] = set()
    todo = [(side, symbol) for side in (0, 1) for symbol in words[side]]
    while todo:
        key = todo.pop()
        rule = rules[key]
        if key not in used and rule and not isinstance(table[key], str):
            used.add(key)
            todo += [(side, symbol) for side in (0, 1) for symbol in str(rule[side])]

    def holds(key: tuple[int, str], bounds: tuple[float, float]) -> bool:
        rule = rules[key]
        assert rule
        return _passes(_Line(rules, rule), table, bounds, 4 * steps, walled=walled)

    loosened = True
    while loosened:
        loosened = False
        for key, side in itertools.product(used, (0, 1)):
            fate = table[key]
            assert not isinstance(fate, str)
            alone = (fate[0], math.inf) if side == 0 else (math.inf, fate[1])
            if fate[side] < math.inf and not holds(key, alone):
                table[key] = (math.inf, fate[1]) if side == 0 else (fate[0], math.inf)
                loosened = True
    for key in used:
        fate = table[key]
        assert not isinstance(fate, str)
        if not holds(key, fate):
            return None
    start = _Line(rules, (*words, 0))
    return False if _passes(start, table, (0, 0), 4 * steps, walled=walled) else None


def test_two_stacks_with_free_pushes_have_decidable_halting() -> None:
    """The control needs no wall before a box that halts."""
    rng = random.Random(0)
    halted = certified = fooled = 0
    for nth in range(1200):
        rules = _free_rules(rng, 1 + nth % 3)
        first, second = (
            "e" + "".join(rng.choices("abcd", k=rng.randint(0, 5))) for _ in "lr"
        )
        words = (first, second)
        answers = (_decide(rules, words, steps) for steps in (60, 400, 3000))
        answer = next((found for found in answers if found is not None), None)
        assert answer is _free_run(rules, words, 3000), (rules, words)
        halted += answer
        certified += not answer
        if answer:
            fooled += _decide(rules, words, 3, walled=False) is False
    assert halted > 300
    assert certified > 300
    assert fooled > 20


def _ackermann(levels: int, start: int) -> tuple[_Free, tuple[str, str]]:
    """Return a program whose level ``i`` symbol, the digit, repeats level ``i - 1``."""
    rules: _Free = {(0, "Z"): ("Z", "", 1), (1, "h"): ("", "", 0), (1, "s"): None}
    rules[0, "b"] = ("", "", 1)
    rules |= {(0, "0"): ("", "0", 0), (1, "0"): ("", "E", 0), (1, "E"): ("0", "", 1)}
    for level in range(1, levels + 1):
        rules[0, str(level)] = (str(level - 1), str(level), 0)
        rules[1, str(level)] = (str(level), "", 1)
    return rules, (f"Z{levels}b", "s" + "h" * start)


def _leaves(level: int, times: int) -> tuple[int, int]:
    """Return how often a box is left to the left, and its steps."""
    if not level:
        return 2 * times, 3 * times
    out, steps = 0, 2 * times
    for _ in range(times):
        out, more = _leaves(level - 1, 1 + out)
        steps += more
    return out, steps


def test_a_run_that_halts_can_be_as_long_as_ackermanns_function() -> None:
    out = 0
    for levels, start in ((0, 5), (1, 8), (2, 2), (2, 3), (3, 2)):
        rules, words = _ackermann(levels, start)
        out, inside = _leaves(levels, start)
        steps = 2 + start + out + inside
        assert _free_run(rules, words, steps)
        assert not _free_run(rules, words, steps - 1)
    assert out == 65534


class _Box:
    """A symbol, all that comes from it, and how often each side was left by."""

    def __init__(self, kind: tuple[int, str], within: _Box | None) -> None:
        self.kind, self.within = kind, within
        self.out, self.last = [0, 0], -1
        self.kids: list[_Box] = []
        self.live, self.used = 1, False

    def around(self) -> list[_Box]:
        """Return the box and those that it is in."""
        return [self, *(self.within.around() if self.within else ())]

    def inner(self) -> list[_Box]:
        """Return the boxes in it."""
        return [box for kid in self.kids for box in (kid, *kid.inner())]


def _check_left(box: _Box, side: int, seen: list[int]) -> None:
    """Check the box, just left by a side, against the steps of the bound."""
    for inner in box.inner():
        fewer = inner.out[side] < box.out[side]
        assert fewer or inner.kind != box.kind
        seen[0] += inner.kind == box.kind
        seen[1] += not fewer
    back = 0
    for kid in box.kids[:: 1 - 2 * side]:
        assert kid.out[side] <= box.out[side] + back
        seen[2] += kid.out[side] > box.out[side]
        assert kid.last == side or not (kid.used and kid.live)
        back += kid.out[1 - side]


def test_a_box_in_one_of_its_kind_is_left_less_often() -> None:
    """The controls are boxes of other kinds, and children without the ways back."""
    rng = random.Random(0)
    seen, halted = [0, 0, 0], 0
    for nth in range(1500):
        rules, pop = _free_rules(rng, 1 + nth % 3), 0
        stacks = [
            [_Box((n, s), None) for s in "e" + "".join(rng.choices("abcd", k=4))]
            for n in (0, 1)
        ]
        at: list[_Box] = []
        for _ in range(40):
            box = stacks[pop].pop()
            around = box.around()
            left = [one for one in at if one not in around]
            for one in left:
                one.out[pop] += 1
                one.last = pop
            for one in left:
                _check_left(one, pop, seen)
            box.used, at = True, around
            rule = rules[box.kind]
            if rule is None:
                assert len({one.kind for one in around}) == len(around)
                halted += len(around) > 2
                break
            kids = [[_Box((n, s), box) for s in rule[n]] for n in (0, 1)]
            stacks = [old + new for old, new in zip(stacks, kids, strict=True)]
            box.kids = kids[0] + kids[1][::-1]
            for one in around:
                one.live += len(box.kids) - 1
            pop = rule[2]
    assert min(seen) > 30, seen
    assert halted > 50


def test_two_stacks_never_hold_more_symbols() -> None:
    """So a state comes back.  The control is three stacks, which do hold more."""
    rng = random.Random(0)
    # Up to 6 symbols of 3 kinds above the tails, split in 7 ways, and what to pop.
    states = 2 * 7 * 3**7
    for _ in range(300):
        assert _grows(_random_program(rng, 2), states) == (False, True)
    assert sum(_grows(_random_program(rng, 3), 200)[0] for _ in range(100)) > 30


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "StackFlow")
    assert second == 2 * first
