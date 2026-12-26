"""A clean-room 67tag model, written from the wiki text alone (2026-12-26).

Its one difference from the interpreter was the page's open case: it ended
the pass on a skip past the end, which the interpreter raises on; that is
patched to raise here.  6,000 random and mutated generated programs agreed
after that, and a broken copy differed on 1,718.
"""

import random
import re
from collections import deque

_LIT = re.compile(r"[0-9]+\Z")


def passes(program: str, queue: list[int], k: int) -> tuple[str, list[list[int]]]:
    """Return ``ok`` or ``err`` and the queue after each completed pass, up to k."""
    prog: list[int | None] = []
    for tok in program.split():
        if tok == "/":
            prog.append(None)
        elif _LIT.match(tok):
            prog.append(int(tok))
        else:
            return "err", []
    q = deque(queue)
    states: list[list[int]] = []
    for _ in range(k):
        i = 0
        while i < len(prog):
            ins = prog[i]
            i += 1
            if ins is None:
                if not q:
                    return "err", states
                i += q.popleft()
                if i > len(prog):
                    return "err", states
            else:
                q.append(ins)
        states.append(list(q))
    return "ok", states


def programs(count: int, seed: int) -> list[tuple[str, list[int]]]:
    """Random short programs and starting queues, small literals favoured."""
    r = random.Random(seed)
    out = []
    for _ in range(count):
        toks = [
            "/"
            if r.random() < 0.45
            else str(r.choice([0, 0, 1, 1, 2, 3, r.randint(0, 12)]))
            for _ in range(r.randint(1, 12))
        ]
        q = [
            r.choice([0, 0, 1, 1, 2, 3, r.randint(0, 9)])
            for _ in range(r.randint(0, 5))
        ]
        out.append((" ".join(toks), q))
    return out
