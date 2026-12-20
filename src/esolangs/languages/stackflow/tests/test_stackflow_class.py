"""How many stacks StackFlow needs: docs/proofs/stackflow-stacks.md."""

from __future__ import annotations

import itertools
import random

from esolangs.languages.stackflow.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks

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
