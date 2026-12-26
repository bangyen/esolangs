"""Model kxgxyo from https://esolangs.org/wiki/Kxgxyo (201297).

A blind reader's copy (2026-12-10), written from the page alone.  Two of our
Decisions are built in: ``a`` at EOF pushes 0 (the copy refused the run), and
``k`` takes an optional ``-`` only (the copy took ``+`` too); the page says
no more than "Numbers are represented using decimal notation".
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random
import re

_NUM = re.compile(r"-?[0-9]+\Z", re.ASCII)


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the characters printed so far."""
    toks = []
    for line in source.split("\n"):
        toks.extend(line.split("#", 1)[0].split())
    prog = []  # (op, arg)
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        if t == "k":
            if i + 1 >= n or not _NUM.match(toks[i + 1]):
                return "err", ""
            prog.append(("k", int(toks[i + 1])))
            i += 2
            continue
        if t in ("x", "g", "y", "o", "a", "z", "r"):
            prog.append((t, 0))
            i += 1
            continue
        return "err", ""
    match = {}
    st = []
    for idx, (op, _) in enumerate(prog):
        if op == "z":
            st.append(idx)
        elif op == "r":
            if not st:
                return "err", ""
            j = st.pop()
            match[j] = idx
            match[idx] = j
    if st:
        return "err", ""
    stack = []
    out = []
    inp = 0
    pc = 0
    steps = 0
    end = len(prog)
    while pc < end:
        if steps >= max_steps:
            return "cap", "".join(out)
        steps += 1
        op, arg = prog[pc]
        if op == "k":
            stack.append(arg)
        elif op == "x":
            if len(stack) < 2:
                return "err", "".join(out)
            b = stack.pop()
            stack[-1] += b
        elif op == "g":
            if not stack:
                return "err", "".join(out)
            stack.append(stack[-1])
        elif op == "y":
            if not stack:
                return "err", "".join(out)
            v = stack.pop()
            if v < 0 or v > 0x10FFFF:
                return "err", "".join(out)
            out.append(chr(v))
        elif op == "o":
            if not stack:
                return "err", "".join(out)
            stack.pop()
        elif op == "a":
            if inp >= len(stdin):
                stack.append(0)  # our Decision: EOF pushes 0
            else:
                stack.append(ord(stdin[inp]))
                inp += 1
        elif op == "z":
            if not stack:
                return "err", "".join(out)
            if stack[-1] == 0:
                pc = match[pc]
        elif op == "r":
            pc = match[pc]
            continue
        pc += 1
    return "ok", "".join(out)


def programs(seed, count, examples):
    """Yield random nested programs, and examples with a word changed."""
    rng = random.Random(seed)
    words = ["k 0", "k 1", "k -1", "k 48", "k +5", "k", "x", "g", "y", "o", "a"]
    words += ["z", "r", "#", "K", "k5", "q"]
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 6)))
        if rng.random() < 0.2:
            code = rng.choice(examples).split(" ")
            code[rng.randrange(len(code))] = rng.choice(words)
            yield " ".join(code), stdin
        else:
            code = "k 66 k 67 k 0 k 3 " * rng.randint(0, 2) + _block(rng, 0)
            if rng.random() < 0.2:
                code = code.replace(" ", "\n", 1)
            if rng.random() < 0.1:
                code = code.replace(" y ", " y # z r k\n", 1)
            if rng.random() < 0.04:
                at = rng.randrange(len(code))
                code = code[:at] + rng.choice("kxgyoazr 1#-+") + code[at + 1 :]
            yield code, stdin


def _block(rng, depth):
    parts = []
    for _ in range(rng.randint(1, 6)):
        number = rng.choice([0, 0, 1, 48, 49, 97, 5, -1, -1, -2, -48])
        choice = rng.choices(
            [f"k {number}", "x", "g", "y", "o", "a", "z"], [6, 2, 3, 2, 1, 1.5, 1.5]
        )[0]
        if choice == "z":
            body = rng.choice(["y ", "o ", "k -1 x ", "g y k -1 x ", "", ""])
            choice = "z " + body + _block(rng, depth + 1) + " r" if depth < 3 else "g"
        parts.append(choice)
    return " ".join(parts)
