"""Whether some input makes an IEBEL program halt: docs/proofs/halting-cost.md."""

from __future__ import annotations

import random

from esolangs.languages.iebel.interpreter import _advance, _Machine, _parse
from esolangs.runtime.io import ScriptedIO
from tests.support.stack_machine import run_machine

#: Bytes that the search tries: a node only asks whether one is 0.
_BYTES = 0, 1, 2, 3, 255


def compile_graph(to: list[tuple[int, int]], goal: int) -> str:
    """Return a program that halts iff its input picks a path from node 0 to ``goal``.

    Register 1 stays 0, so once register 0 is 1 the line ``0 1 c`` jumps to ``c``.
    Register 3 stays 0 as well, and a node compares the byte it reads with that.
    """
    end = 1 + 3 * len(to)
    lines = ["0 1 0"]
    for ways in to:
        zero, other = (end if way == goal else 1 + 3 * way for way in ways)
        lines += ["2 2 -3", f"2 3 {other}", f"0 1 {zero}"]
    return "\n".join(lines)


def _bytes_that_halt(code: str) -> bytes | None:
    """Return an input on which the program halts, if there is one."""
    ops = _parse(code)
    start: tuple[int, tuple[int, ...]] = 0, (0,) * 256
    seen, todo = {start}, [(start, b"")]
    for state, read in todo:
        if state[0] == len(ops):
            return read
        reads = ops[state[0]].c == -3
        for byte in _BYTES if reads else (None,):
            after, _ = _advance(state, ops, byte)
            if after not in seen:
                seen.add(after)
                todo.append((after, read if byte is None else read + bytes([byte])))
    return None


def test_the_input_picks_a_path_in_a_graph() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(200):
        size = rng.randint(3, 9)
        to = [(rng.randrange(size), rng.randrange(size)) for _ in range(size)]
        goal, reached = rng.randrange(1, size), {0}
        for _ in range(size):
            reached |= {into for node in reached if node != goal for into in to[node]}
        code = compile_graph(to, goal)
        read = _bytes_that_halt(code)
        assert (read is not None) == (goal in reached), (to, goal)
        if read is not None:
            machine = _Machine(code, ScriptedIO(read.decode("latin-1")))
            assert run_machine(machine, 1000) == "halt"
        count[read is not None] += 1
    assert min(count) > 20, count


def _random_dag(rng: random.Random, size: int) -> list[tuple[int, int]]:
    """Return two ways out of each node, to a later node or to ``size``, the end."""
    return [
        (rng.randint(node + 1, size), rng.randint(node + 1, size))
        for node in range(size)
    ]


def compile_endless(to: list[tuple[int, int]], goal: int) -> str:
    """Return a program that runs forever iff its input picks a path to ``goal``.

    The graph has no cycle, so every other path comes to the end and halts.
    """
    lines = compile_graph(to, len(to)).splitlines()
    lines[1 + 3 * goal] = f"0 1 {1 + 3 * goal}"
    return "\n".join(lines)


def _bytes_that_run_on(code: str) -> bytes | None:
    """Return an input on which the program runs forever, if there is one.

    Such a run reads finitely often, so it comes to a cycle that reads nothing.
    """
    ops = _parse(code)
    start: tuple[int, tuple[int, ...]] = 0, (0,) * 256
    seen, todo = {start}, [(start, b"")]
    for state, read in todo:
        # Run to the next read, the end, or a cycle without one.
        here, steps = state, set()
        while here[0] < len(ops) and ops[here[0]].c != -3 and here not in steps:
            steps.add(here)
            here = _advance(here, ops, None)[0]
        if here in steps:
            return read
        if here[0] == len(ops):
            continue
        for byte in _BYTES:
            after, _ = _advance(here, ops, byte)
            if after not in seen:
                seen.add(after)
                todo.append((after, read + bytes([byte])))
    return None


def test_an_input_that_runs_forever_picks_a_path() -> None:
    """The control is the halting program on the same graph, which never runs on."""
    rng = random.Random(1)
    count = [0, 0]
    for _ in range(200):
        size = rng.randint(3, 9)
        to = _random_dag(rng, size)
        goal, reached = rng.randrange(1, size), {0}
        for _ in range(size):
            reached |= {into for node in reached if node < size for into in to[node]}
        code = compile_endless(to, goal)
        read = _bytes_that_run_on(code)
        assert (read is not None) == (goal in reached), (to, goal)
        assert _bytes_that_run_on(compile_graph(to, goal)) is None
        if read is not None:
            machine = _Machine(code, ScriptedIO(read.decode("latin-1")))
            assert run_machine(machine, 1000) == "limit"
        count[read is not None] += 1
    assert min(count) > 20, count
