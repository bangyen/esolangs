"""Model Lorry from https://esolangs.org/wiki/Lorry (98960).

A blind reader's copy (2026-12-10), written from the page alone.  One of our
Decisions is built in: the depots print on one line; the page says no more
than "output the (first few) depots".  Whitespace is not among the page's six
characters, so it is an error (2026-12-31).
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the depots printed at a halt."""
    prog = source
    stack, match = [], {}
    for i, c in enumerate(prog):
        if c not in "><+-[]":
            return "err", ""
        if c == "[":
            stack.append(i)
        elif c == "]":
            if not stack:
                return "err", ""
            j = stack.pop()
            match[i], match[j] = j, i
    if stack:
        return "err", ""
    vals = []
    for t in stdin.split():
        if not t.isascii() or not t.isdigit():
            return "err", ""
        vals.append(int(t))
    tape = [0, *vals]
    last = max(1, len(vals))
    pos = tank = pc = steps = 0
    while pc < len(prog):
        if steps >= max_steps:
            return "cap", ""
        steps += 1
        c = prog[pc]
        if c == ">":
            if tank:
                pos += 1
                tank -= 1
                if pos >= len(tape):
                    tape.append(0)
                last = max(last, pos)
        elif c == "<":
            if tank and pos > 0:
                pos -= 1
                tank -= 1
        elif c == "+":
            if tank:
                tank -= 1
                if pos:
                    tape[pos] += 1
        elif c == "-":
            if pos == 0:
                tank += 1
            elif tape[pos]:
                tape[pos] -= 1
                tank += 1
        elif c == "[":
            if tank:
                tank -= 1
            else:
                pc = match[pc]
        elif tank:
            tank -= 1
            pc = match[pc]
        pc += 1
    tape += [0] * (last + 1 - len(tape))
    return "ok", " ".join(map(str, tape[1 : last + 1])) + "\n"


def programs(seed, count, examples):
    """Yield random nested programs, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = " ".join(str(rng.randint(0, 6)) for _ in range(rng.randint(0, 4)))
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("<>+-[] x")
            yield "".join(code), stdin
        else:
            yield "-" * rng.randint(0, 6) + _block(rng, 0), stdin


def _block(rng, depth):
    parts = []
    for _ in range(rng.randint(1, 9)):
        choice = rng.choices([">", "<", "+", "-", "---", "["], [3, 2.5, 3, 5, 1, 1.5])[
            0
        ]
        if choice == "[":
            choice = "[" + _block(rng, depth + 1) + "]" if depth < 3 else "-"
        parts.append(choice)
    return "".join(parts)
