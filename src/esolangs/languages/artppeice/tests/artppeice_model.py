"""Model artppeice from https://esolangs.org/wiki/Artppeice (201757).

A blind reader's copy (2026-12-25), written from the page alone.  Four of our
Decisions are built in: quits print with no separator (the copy ended each
with a newline); renaming onto another existing queue halts (the copy
overwrote it); the cyclic-tag rule ``-!- <1> bits`` is an error (the copy
read it as ``<1> bits``); and only a final newline may be blank (the copy
skipped every blank line).  Three more readings are ours, which our docstring
states but does not list as Decisions: each form is spelled with single
spaces and nothing around it (the copy allowed any whitespace), a ``<N>``
name may hold ``<`` (the copy refused it), and an empty program is an error
(the copy looped forever).

Model fix: a timestamp opens every line and is two digits a field, as the
page says: "Timestamps are written in format <code>hh:mm:ss</code>", and
every row of its table opens with ''timestamp'' (the copy made it optional,
with any digit count).
"""

import random
import re
from collections import deque

# Ours: every form is spelled with single spaces (the copy took ``\s+``).
# Model fix: "written in format hh:mm:ss" and present on every line.
_TS = re.compile(r"^\d\d:\d\d:\d\d ")
_JOIN = re.compile(r"^-!- (\S+) has joined\.(?: \((.*)\))?$")
_QUIT = re.compile(r"^-!- (\S+) has quit\.(?: \((.*)\))?$")
_NICK = re.compile(r"^-!- (\S+) has changed nick to (\S+)\.$")
# Ours: ``-!- <1> bits`` matches no form (the copy accepted the prefix), and
# a name may hold ``<`` (the copy refused it).
_MSG = re.compile(r"^<([^>\s]+)>(?: (.*))?$")
_CMT = re.compile(r"^\* \S+(?: .*)?$")


def _parse(source):
    prog = []
    lines = source.split("\n")
    # Ours: a final newline is allowed; any other blank line is an error.
    if lines[-1] == "":
        lines.pop()
    for raw in lines:
        if not _TS.match(raw):
            return None
        line = _TS.sub("", raw, count=1)
        m = _JOIN.match(line)
        if m:
            init = None if m.group(2) is None else m.group(2).split()
            prog.append(("join", m.group(1), init))
            continue
        m = _QUIT.match(line)
        if m:
            prog.append(("quit", m.group(1), m.group(2)))
            continue
        m = _NICK.match(line)
        if m:
            prog.append(("nick", m.group(1), m.group(2)))
            continue
        m = _MSG.match(line)
        if m:
            prog.append(("msg", m.group(1), (m.group(2) or "").split()))
            continue
        if _CMT.match(line):
            prog.append(("nop", None, None))
            continue
        return None
    return prog


def run(source, stdin, max_steps):
    """Return ``ok``, ``err``, ``eof`` or ``cap`` and the output so far."""
    out = []
    try:
        prog = _parse(source)
        # Ours: an empty program is an error, not an endless loop.
        if not prog:
            return "err", ""
        vars_ = {}
        pos = 0
        n = len(stdin)
        steps = 0
        pc = 0
        while steps < max_steps:
            op, a, b = prog[pc]
            steps += 1
            pc = (pc + 1) % len(prog)
            if op == "join":
                if a in vars_:
                    continue
                if b is None:
                    if pos >= n:
                        return "eof", "".join(out)
                    nl = stdin.find("\n", pos)
                    end = n if nl < 0 else nl
                    words = stdin[pos:end].split()
                    pos = end + 1 if nl >= 0 else n
                    vars_[a] = deque(words)
                else:
                    vars_[a] = deque(b)
            elif op == "quit":
                if a not in vars_:
                    continue
                q = vars_.pop(a)
                # Ours: quits print with no separator.
                out.append(" ".join(q) if b is None else b)
            elif op == "nick":
                if a in vars_ and a != b:
                    # Ours: renaming onto another existing queue halts.
                    if b in vars_:
                        return "ok", "".join(out)
                    vars_[b] = vars_.pop(a)
            elif op == "msg":
                q = vars_.get(a)
                if not q:
                    return "ok", "".join(out)
                w = q.popleft()
                t = vars_.get(w)
                if t is None:
                    return "ok", "".join(out)
                t.extend(b)
        return "cap", "".join(out)
    except Exception:
        return "err", "".join(out)


_NAMES = ["a", "b", "0", "1"]


def programs(seed, count, examples):
    """Yield random logs over every form, and examples with a character changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(
            " ".join(rng.choice("01") for _ in range(rng.randint(0, 4))) + "\n"
            for _ in range(rng.randint(0, 3))
        )
        if rng.random() < 0.25:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("01ab <>()-.*:\n")
            yield "".join(code), stdin
        else:
            lines = (_line(rng) for _ in range(rng.randint(1, 7)))
            yield "\n".join(f"00:00:0{rng.randint(0, 9)} {x}" for x in lines), stdin


def _line(rng):
    name = rng.choice(_NAMES)
    words = " ".join(rng.choice(_NAMES) for _ in range(rng.randint(0, 3)))
    kind = rng.choices(range(7), [3, 1, 3, 1, 1.5, 6, 0.5])[0]
    if kind == 0:
        return f"-!- {name} has joined. ({words})"
    if kind == 1:
        return f"-!- {name} has joined."
    if kind == 2:
        return f"-!- {name} has quit."
    if kind == 3:
        return f"-!- {name} has quit. ({words})"
    if kind == 4:
        return f"-!- {name} has changed nick to {rng.choice(_NAMES)}."
    if kind == 5:
        return f"<{name}> {words}" if words else f"<{name}>"
    return f"* {name} waves"
