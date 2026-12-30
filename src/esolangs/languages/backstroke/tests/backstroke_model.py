"""Model Backstroke from https://esolangs.org/wiki/Backstroke (203257).

A blind reader's copy (2026-12-19), written from the page alone.  Two of our
Decisions are built in: the final instruction list, first to last that is not
``[(0)]`` widened to the pointer's instruction, is the output (the page has no
I/O), on an ``Instructions:`` line with the pointer's instruction bracketed;
and a nop is any identity
permutation, so ``[0 (1)]`` counts as a nop for the halt, where the copy
counted only ``[(0)]`` (the page: nops "do nothing and can be written as
``[(0)]``").  Framing only: instructions print with their spacing
normalized, and the list ends in a newline.
"""

import random
import re

_TOK = re.compile(r"\[[^\[\]]*\]")
NOP = "[(0)]"


def _parse(source):
    """-> list of (a, k, p, text) or None; nops (length-1) get a=None."""
    pos = 0
    out = []
    s = source
    while True:
        while pos < len(s) and s[pos].isspace():
            pos += 1
        if pos >= len(s):
            break
        m = _TOK.match(s, pos)
        if not m:
            return None
        pos = m.end()
        items = m.group(0)[1:-1].split()
        # Framing: ours prints an instruction with single spaces.
        text = "[" + " ".join(items) + "]"
        if not items:
            return None
        a = []
        p = k = None
        for j, it in enumerate(items):
            if it.startswith("(") and it.endswith(")"):
                if p is not None:
                    return None
                it2 = it[1:-1]
                p = j
                if not it2.isdigit():
                    return None
                k = int(it2)
                a.append(k)
            else:
                if not it.isdigit():
                    return None
                a.append(int(it))
        n = len(a)
        if p is None or sorted(a) != list(range(n)) or a[p] != k:
            return None
        out.append((tuple(a), k, p, text))
    return out


def _live(t):
    """Our Decision: an instruction that permutes nothing is a nop."""
    return t is not None and t[0] != tuple(range(len(t[0])))


class _M:
    def __init__(self, ins):
        self.d = {}
        for i, t in enumerate(ins):
            if len(t[0]) != 1:
                self.d[i] = t
        self.pos = 0
        live = [i for i, t in self.d.items() if _live(t)]
        self.hi = max(live) if live else -1
        self.steps = 0

    def halted(self):
        return self.pos > self.hi

    def step(self):
        d = self.d
        t = d.get(self.pos)
        if t is not None:
            a, k, p, _ = t
            s = self.pos - k
            old = [d.get(s + a[j]) for j in range(len(a))]
            for j, v in enumerate(old):
                if v is None:
                    d.pop(s + j, None)
                else:
                    d[s + j] = v
            self.pos = s + p
            e = s + len(a) - 1
            if e >= self.hi or not _live(d.get(self.hi)):
                h = max(self.hi, e)
                if not any(map(_live, d.values())):
                    h = -1 - 10**9
                while not _live(d.get(h)) and h >= -(10**9):
                    h -= 1
                self.hi = h
        self.pos += 1
        self.steps += 1

    def span(self):
        """The texts from the first stored to the last, and the pointer's, marked."""
        lo, hi = min([*self.d, self.pos]), max([*self.d, self.pos])
        texts = [self.d[i][3] if i in self.d else NOP for i in range(lo, hi + 1)]
        texts[self.pos - lo] = f"[{texts[self.pos - lo]}]"
        return texts


def run(source, stdin, max_steps):  # noqa: ARG001 -- Backstroke reads nothing
    """Return ``ok``, ``err`` or ``cap`` and the instruction list at a halt."""
    try:
        ins = _parse(source)
        if ins is None:
            return ("err", "")
        m = _M(ins)
        while True:
            if m.halted():
                break
            if m.steps >= max_steps:
                return ("cap", "")
            m.step()
        return ("ok", "Instructions: " + " ".join(m.span()) + "\n")
    except Exception:
        return ("err", "")


def programs(seed, count, examples):
    """Yield random programs, the first example spliced in, and examples changed."""
    rng = random.Random(seed)
    for _ in range(count):
        u = rng.random()
        if u < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("[]() 0123")
            yield "".join(code), ""
            continue
        ins = [_instruction(rng) for _ in range(rng.randint(0 if u < 0.45 else 1, 8))]
        if u < 0.45:
            at = rng.randint(0, len(ins))
            ins[at:at] = _TOK.findall(examples[0])
        yield " ".join(ins), ""


def _instruction(rng):
    n = rng.choices(range(1, 7), [1.2, 3, 4, 2, 1, 0.5])[0]
    perm = list(range(n))
    if rng.random() < 0.9:
        rng.shuffle(perm)
    k = rng.randrange(n)
    return (
        "[" + " ".join(f"({x})" if i == k else str(x) for i, x in enumerate(perm)) + "]"
    )
