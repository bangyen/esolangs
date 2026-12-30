"""Model Emblema from https://esolangs.org/wiki/Emblema (202346).

A blind reader's copy (2026-12-03), written from the page alone and never
run by its author.  It left two readings as flags; triage picks each one,
and both are among our Decisions: ``!`` switches the current register, the
values staying (``swap_values=False``; the page says only "Swaps the
registers"), and the current register carries over from line to line
(``reset_current=False``; the page does not say).  It already read our
token Decision as we do: alphanumeric runs are labels, so ``rr`` is a
label.  Two more of our Decisions are built in:

* A block entered with the current register at 0 is an error (the copy
  skipped the body); the page's ``r`` would pass zero on the first cycle.
* A block ends only when ``r`` "becomes zero": one that ``r`` drives below
  zero keeps running (the copy ended it at ``r <= 0``).

The counters print as ``Counter a: ...`` and ``Counter b: ...`` lines at
the halt, the current one bracketed, then ``Register r: ...``, our Decision
for a page with no I/O; ``r`` keeps its count from line to line (the copy
reset it on each line, unobservable before ``r`` was printed).  ``stdin`` is
unread.  Framing: a line's end jump counts a step, as the
copy counted only tokens and so never capped a loop of bare-label lines.
"""

import random
import re

_TOK = re.compile(r"[A-Za-z0-9]+|\S")


def _tokenize(line):
    out = []
    for m in _TOK.finditer(line):
        t = m.group(0)
        if t[0].isalnum() and t.isascii():
            if len(t) >= 2:
                out.append(("label", t))
            elif t == "r":
                out.append(("cmd", "r"))
            else:
                raise ValueError(
                    f"single alphanumeric {t!r} is neither label nor command"
                )
        elif t in "+!*{}":
            out.append(("cmd", t))
        else:
            raise ValueError(f"bad character {t!r}")
    return out


def _parse(source):
    lines = []
    for raw in source.splitlines():
        if not raw.strip():
            continue
        toks = _tokenize(raw)
        if toks[0][0] != "label":
            raise ValueError("line must start with a label")
        if len(toks) < 2:
            raise ValueError("line needs a start and an end label")
        if toks[-1][0] != "label":
            raise ValueError("line must end with a label")
        body = toks[1:-1]
        depth = 0
        for k, v in body:
            if k != "cmd":
                continue
            if v == "{":
                depth += 1
                if depth > 1:
                    raise ValueError("nested block")
            elif v == "}":
                depth -= 1
                if depth < 0:
                    raise ValueError("unmatched }")
            elif v == "r" and depth == 0:
                raise ValueError("r outside a block")
        if depth:
            raise ValueError("unclosed {")
        lines.append((toks[0][1], body, toks[-1][1]))
    if not lines:
        raise ValueError("empty program")
    index = {}
    for i, (name, _, _) in enumerate(lines):
        if name in index:
            raise ValueError(f"duplicate label {name}")
        index[name] = i
    for _, body, end in lines:
        for k, v in [*body, ("label", end)]:
            if k == "label" and v not in index:
                raise ValueError(f"undefined label {v}")
    return lines, index


def run(source, stdin, max_steps, *, swap_values=False, reset_current=False):
    """Return ``ok``, ``err`` or ``cap`` and ``a b`` at the halt."""
    del stdin  # the page has no input
    try:
        lines, index = _parse(source)
    except ValueError:
        return "err", ""
    regs = [0, 0]
    cur = 0
    steps = 0
    pc = 0
    r = 0
    while True:
        name, body, end = lines[pc]
        if reset_current:
            cur = 0
        i = 0
        jump = None
        loop_start = None
        n = len(body)
        while i < n:
            steps += 1
            if steps > max_steps:
                return "cap", ""
            k, v = body[i]
            if k == "label":
                if regs[0] == regs[1]:
                    jump = v
                    break
            elif v == "+":
                regs[cur] += 1
            elif v == "*":
                regs[cur] = 0
            elif v == "!":
                if swap_values:
                    regs[0], regs[1] = regs[1], regs[0]
                else:
                    cur ^= 1
            elif v == "{":
                r = regs[cur]
                if r == 0:
                    # Our Decision: no defined count, an error (was: skip).
                    return "err", ""
                loop_start = i + 1
            elif v == "r":
                r -= 1
            elif v == "}":
                r -= 1
                # "if it becomes zero then the loop ends" (was: r > 0).
                if r != 0:
                    i = loop_start
                    continue
                loop_start = None
            i += 1
        if jump is None:
            if name == end:
                shown = [str(v) for v in regs]
                shown[cur] = f"[{shown[cur]}]"
                return "ok", (
                    f"Counter a: {shown[0]}\nCounter b: {shown[1]}\nRegister r: {r}"
                )
            jump = end
            # Framing: the end jump counts a step, or a line of labels alone
            # would loop without reaching the cap.
            steps += 1
            if steps > max_steps:
                return "cap", ""
        pc = index[jump]


def programs(seed, count, examples):
    """Yield random programs over every command, and examples with a change."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("+!*{}r ax\n")
            yield "".join(code), ""
            continue
        names = [f"l{k}" for k in range(rng.randint(1, 4))]
        lines = []
        for name in names:
            body = []
            for _ in range(rng.randint(0, 6)):
                roll = rng.random()
                if roll < 0.2:
                    inner = rng.choices("+!*r", k=rng.randint(1, 4))
                    inner += ["rr"] * (rng.random() < 0.03)  # a label: undefined
                    body.append("+ { " + " ".join(inner) + " }")
                elif roll < 0.3:
                    body.append(rng.choice(names))
                else:
                    body.append(rng.choice("++!!*"))
            if rng.random() < 0.03:
                body.append(rng.choice(["x", "-", "{", "}", "r", "qq"]))
            lines.append(" ".join([name, *body, rng.choice(names)]))
        yield "\n".join(lines), ""
