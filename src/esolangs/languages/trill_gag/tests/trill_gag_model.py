"""Clean-room Trill Gag model, written from the wiki page alone (2026-12-28).

A subagent that never saw this repository wrote it from rev. 208658; it
agreed with the interpreter step for step on 3,000 random programs and every
generated row at n = 1..4, except where the interpreter raises on a 2-step
move from the last value, which this model wraps modulo the length.
"""

import random


def trace(
    queue: list[int], program: list[int], steps: int
) -> tuple[str, list[tuple[int, tuple[int, ...]]]]:
    """Return ("err" or "cap", states): states[j] is (ip, queue) after j steps."""
    q = list(queue)
    ip, size = 0, len(program)
    states = [(ip, tuple(q))]
    for _ in range(steps):
        if not q:
            return "err", states
        if q[0]:
            q[0] -= 1
            q.append(program[ip])
            ip = (ip + 2) % size
        else:
            del q[0]
            ip = (ip + 1) % size
        states.append((ip, tuple(q)))
    return "cap", states


def programs(count: int, seed: int) -> list[tuple[list[int], list[int]]]:
    """Random (queue, program) pairs: values below 4, programs up to 8 long."""
    rng = random.Random(seed)
    return [
        (
            [rng.randrange(4) for _ in range(rng.randrange(5))],
            [rng.randrange(4) for _ in range(rng.randrange(1, 9))],
        )
        for _ in range(count)
    ]
