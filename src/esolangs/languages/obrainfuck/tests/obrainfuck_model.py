"""Model oBrainfuck from https://esolangs.org/wiki/OBrainfuck (163644).

A blind reader's copy (2026-12-25), written from the page alone: the k-th
``[`` is ``goto Rk;Lk:`` and the k-th ``]`` is ``Rk:if(*cur)goto Lk;``, and
unequal counts are an error.  The page says only that ``+-<>,.`` "work
same" as brainfuck, so the copy took cells, tape and EOF from general
knowledge.  One of our Decisions is built in: "Cells, tape growth and ``,``
follow this repo's Brainfuck", whose own Decision is that ``<`` at the
leftmost cell adds a fresh zero cell to its left; the copy made it an
error.  Its other choices (cells modulo 256, ``,`` at EOF ends the run,
other characters are comments) already agree with our Brainfuck.
"""

import random

CMDS = set("+-<>,.[]")


def run(source, stdin, max_steps):
    """Return ``ok``, ``err``, ``eof`` or ``cap`` and the output so far."""
    try:
        prog = [c for c in source if c in CMDS]
        opens = [i for i, c in enumerate(prog) if c == "["]
        closes = [i for i, c in enumerate(prog) if c == "]"]
        if len(opens) != len(closes):
            return ("err", "")  # a goto with no label: no meaning
        match = {}
        for o, c in zip(opens, closes, strict=True):
            match[o] = c
            match[c] = o
        tape = [0]
        ptr = 0
        pc = 0
        inp = 0
        out = []
        steps = 0
        n = len(prog)
        while pc < n:
            if steps >= max_steps:
                return ("cap", "".join(out))
            steps += 1
            c = prog[pc]
            if c == "+":
                tape[ptr] = (tape[ptr] + 1) & 255
            elif c == "-":
                tape[ptr] = (tape[ptr] - 1) & 255
            elif c == ">":
                ptr += 1
                if ptr == len(tape):
                    tape.append(0)
            elif c == "<":
                if ptr == 0:
                    # Ours: the tape grows left (our Brainfuck's Decision).
                    tape.insert(0, 0)
                    ptr += 1
                ptr -= 1
            elif c == ".":
                out.append(chr(tape[ptr]))
            elif c == ",":
                if inp >= len(stdin):
                    return ("eof", "".join(out))
                tape[ptr] = ord(stdin[inp]) & 255
                inp += 1
            elif c == "[":
                pc = match[pc]  # goto Rk: land on the ']' check
                continue
            elif c == "]" and tape[ptr]:
                pc = match[pc] + 1  # goto Lk
                continue
            pc += 1
        return ("ok", "".join(out))
    except Exception:
        return ("err", "")


def programs(seed, count, examples):
    """Yield random programs, brackets in any order, and changed examples."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 4)))
        if rng.random() < 0.25:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("+-<>,.[] x")
            yield "".join(code), stdin
            continue
        body = rng.choices("+-<>,.", [4, 4, 2, 2, 1, 1.5], k=rng.randint(1, 20))
        pairs = rng.choices([0, 1, 2, 3], [1, 4, 3, 1])[0]
        for _ in range(pairs):
            for char in "[]":
                body.insert(rng.randint(0, len(body)), char)
        if rng.random() < 0.05:
            body.insert(rng.randint(0, len(body)), rng.choice("[]"))
        yield "".join(body), stdin
