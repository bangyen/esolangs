"""Model Combientièm from https://esolangs.org/wiki/Combientièm (109107).

A blind reader's copy (2026-12-10), written from the page alone.  One of our
Decisions is built in: the page has no I/O, so the state at exit is the
output.  The copy printed the current definition alone, our Decision then;
since 2026-12-29 its ``out`` prints the whole state in our format (every
non-empty entry and the pointer's, by code point, the pointer's bracketed,
then the continuation and the mode), from the copy's own dictionary,
pointer, continuation and mode.  The copy's own
reading of whitespace (a character like any other) is our second Decision as
well.  Framing only: an error prints nothing, as ours prints the state at exit
alone.
"""

import json
import random


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the state at exit."""
    del stdin  # Combientièm has no input.
    interp, comp = 0, 1
    d = {}
    ptr = ("猫", interp)
    d[ptr] = []
    mode = interp
    cont = list(reversed(source))  # top of stack = first char
    steps = 0

    def out():
        entries = []
        for key in sorted(k for k in {*d, ptr} if d.get(k) or k == ptr):
            text = json.dumps("".join(d.get(key, [])), ensure_ascii=False)
            name = json.dumps(key[0], ensure_ascii=False)
            entry = f"({name}, {('Interp', 'Comp')[key[1]]}) = {text}"
            entries.append(f"[{entry}]" if key == ptr else entry)
        rest = json.dumps("".join(reversed(cont)), ensure_ascii=False)
        return (
            f"Dictionary: {' '.join(entries)}\nContinuation: {rest}\n"
            f"Mode: {('Interp', 'Comp')[mode]}\n"
        )

    while cont:
        if steps >= max_steps:
            return "cap", out()
        steps += 1
        x = cont.pop()
        e = d.get((x, mode))
        if e:
            if mode == interp:
                cont.extend(reversed(e))
            else:
                mode = interp
                cont.append("R")
                cont.extend(reversed(e))
            continue
        if mode == interp:
            if x == "N" or x == "M":
                if not cont:
                    return "err", ""
                y = cont.pop()
                ptr = (y, interp if x == "N" else comp)
                d[ptr] = []
                mode = comp
            elif x == "R":
                mode = comp
        else:
            if x == "D":
                mode = interp
            elif x == "L":
                if not cont:
                    return "err", ""
                d.setdefault(ptr, []).append(cont.pop())
            else:
                d.setdefault(ptr, []).append(x)
    return "ok", out()


def programs(seed, count, examples):
    """Yield random programs over every command, and mutated examples."""
    rng = random.Random(seed)
    alphabet = "NNMMRDDLLabcab猫 猫N"
    for _ in range(count):
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(alphabet)
            yield "".join(code), ""
        else:
            yield "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 40))), ""
