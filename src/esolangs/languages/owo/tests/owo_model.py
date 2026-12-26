"""Model OwO from https://esolangs.org/wiki/OwO (207377).

A blind reader's copy (2026-12-19), written from the page alone; its option
switches are fixed at the readings it chose (``>`` moves then increments, ``-``
keeps a 0, the ``/`` search wraps), the same as ours.  One of our Decisions is
built in: a program with no commands halts, where the copy reported a cap; the
page says only that instructions run "in an implicit infinite loop".
"""

import random


def run(source, stdin, max_steps, cells=7):
    """Return ``ok``, ``eof``, ``err`` or ``cap`` and the output so far."""
    try:
        return _run(source, stdin, max_steps, cells)
    except Exception:
        return ("err", "")


def _run(source, stdin, max_steps, cells):
    prog = [c for c in source if c in "><-!/.,"]
    out = []
    if not prog:
        # Our Decision: a program with no commands halts.
        return ("ok", "")
    n = len(prog)
    tape = [0] * cells
    p = 0
    pc = 0
    inp = 0
    steps = 0
    while True:
        if steps >= max_steps:
            return ("cap", "".join(out))
        c = prog[pc]
        steps += 1
        pc += 1
        if c == ">":
            p = (p + 1) % cells
            tape[p] += 1
        elif c == "-":
            if tape[p] != 0:
                tape[p] -= 1
        elif c == "!":
            return ("ok", "".join(out))
        elif c == "/":
            if tape[p] == 0:
                j = pc
                found = False
                for k in range(n):
                    idx = (j + k) % n
                    if prog[idx] == "/":
                        pc = idx + 1
                        found = True
                        break
                if not found:
                    pc = n
        elif c == ".":
            out.append(chr(tape[p] % 256))
        elif c == ",":
            if inp >= len(stdin):
                return ("eof", "".join(out))
            tape[p] = ord(stdin[inp])
            inp += 1
        if pc >= n:
            pc = 0


def programs(seed, count, examples):
    """Yield random programs over every command, and examples with one change."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 5)))
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(">-!/., x")
            yield "".join(code), stdin
        else:
            parts = [">->", ">", "-", "!", "/", ".", ",", "x", " ", "-" * 48]
            weights = [2, 3, 3, 0.25, 1.4, 1.6, 0.5, 0.1, 0.1, 0.3]
            yield "".join(rng.choices(parts, weights, k=rng.randint(1, 30))), stdin
