"""Model Turing Code from https://esolangs.org/wiki/Turing_code (204341).

A blind reader's copy (2026-12-10), written from the page alone, DTM only.
Five of our Decisions are built in, each marked where it acts:

* ``-[...]`` puts its last item at -1 (the blind copy put the first there);
* numbers are non-negative integers (the copy read ``-?digits(.digits)?``);
* two rules reading one symbol are refused when parsed, not when matched;
* whitespace is required only after ``set`` and between words, so
  ``!!DTMset stateA`` reads as ``!!DTM``, ``set state A``;
* a ``set`` may not repeat for one side of the tape or for the state.
"""

# ruff: noqa: C901 -- the blind copy keeps its one parser loop.

import random
import re


class _Err(Exception):  # noqa: N818 -- the blind copy's name
    pass


_IDS = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# Decision: numbers are non-negative integers.
_NUM = re.compile(r"[0-9]+")


def _strip(src):
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while True:
                if j >= n:
                    raise _Err("unclosed string")
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == '"':
                    break
                j += 1
            out.append(src[i : j + 1])
            i = j + 1
        elif c == "#":
            while i < n and src[i] != "\n":
                i += 1
        elif src.startswith("(*", i):
            j = src.find("*)", i + 2)
            if j < 0:
                raise _Err("unclosed comment")
            out.append(" ")
            i = j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


class _P:
    def __init__(self, s):
        self.s = s
        self.i = 0

    def ws(self):
        while self.i < len(self.s) and self.s[self.i] in " \t\r\n\f\v":
            self.i += 1

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else ""

    def eat(self, ch):
        if self.peek() != ch:
            raise _Err("expected " + ch)
        self.i += 1

    def value(self):
        if self.peek() == '"':
            j = self.i + 1
            buf = []
            s = self.s
            while True:
                if j >= len(s):
                    raise _Err("unclosed string")
                if s[j] == "\\":
                    if j + 1 >= len(s):
                        raise _Err("bad escape")
                    buf.append(s[j + 1])
                    j += 2
                    continue
                if s[j] == '"':
                    break
                buf.append(s[j])
                j += 1
            self.i = j + 1
            return ("s", "".join(buf))
        m = _NUM.match(self.s, self.i)
        if not m:
            raise _Err("bad value")
        self.i = m.end()
        return ("n", int(m.group(0)))


def _parse(src):
    p = _P(_strip(src))
    pos, neg = {}, {}
    state = None
    rules = {}
    header = None
    first = True
    done = set()  # Decision: each `set` (state, tape, tape -) at most once.
    while True:
        p.ws()
        if p.i >= len(p.s):
            break
        if p.s.startswith("!!", p.i):
            # Decision: the header is the literal `!!DTM`; no space need follow.
            w = next(
                (h for h in ("!!DTM", "!!NDTM", "!!RTM") if p.s.startswith(h, p.i)),
                None,
            )
            if w is None or header is not None or not first:
                raise _Err("header")
            p.i += len(w)
            header = w
            first = False
            continue
        if header is None:
            raise _Err("no header")
        first = False
        m = _IDS.match(p.s, p.i)
        if not m:
            raise _Err("illegal char")
        name = m.group(0)
        end = m.end()
        if name == "set" and not p.s.startswith("{", end):
            p.i += 3
            if p.peek() not in (" ", "\t", "\n", "\r"):
                raise _Err("set")
            p.ws()
            # Decision: `state` and `tape` need no space after them.
            kw = next((k for k in ("state", "tape") if p.s.startswith(k, p.i)), None)
            if kw is None:
                raise _Err("set kw")
            p.i += len(kw)
            if kw == "tape":
                p.ws()
                negative = False
                if p.peek() == "-":
                    negative = True
                    p.i += 1
                if negative in done:
                    raise _Err("tape set twice")
                done.add(negative)
                p.eat("[")
                vals = []
                p.ws()
                if p.peek() == "]":
                    p.i += 1
                else:
                    while True:
                        p.ws()
                        vals.append(p.value())
                        p.ws()
                        c = p.peek()
                        p.i += 1
                        if c == "]":
                            break
                        if c != ",":
                            raise _Err("list")
                (neg if negative else pos).clear()
                for k, v in enumerate(vals):
                    (neg if negative else pos)[k] = v
            else:
                if "state" in done:
                    raise _Err("state set twice")
                done.add("state")
                p.ws()
                m3 = _IDS.match(p.s, p.i)
                if not m3:
                    raise _Err("state name")
                p.i = m3.end()
                state = m3.group(0)
            continue
        # state definition
        p.i = end
        if p.peek() != "{":
            raise _Err("expected {")
        p.i += 1
        if name in rules:
            raise _Err("duplicate state")
        rl = []
        while True:
            p.ws()
            r = p.value()
            p.ws()
            p.eat(",")
            p.ws()
            w = p.value()
            p.ws()
            p.eat(",")
            p.ws()
            mv = p.peek()
            if mv not in ("R", "L", "Z"):
                raise _Err("move")
            p.i += 1
            p.ws()
            p.eat(",")
            p.ws()
            m4 = _IDS.match(p.s, p.i)
            if not m4:
                raise _Err("new state")
            p.i = m4.end()
            ns = m4.group(0)
            # Decision: a state reading one symbol twice is refused at once.
            if any(x[0] == r for x in rl):
                raise _Err("ambiguous")
            rl.append((r, w, mv, ns))
            p.ws()
            c = p.peek()
            p.i += 1
            if c == "}":
                break
            if c != "|":
                raise _Err("rule sep")
        rules[name] = rl
    if header is None or state is None:
        raise _Err("missing")
    if header != "!!DTM":
        raise _Err("non-DTM")
    return pos, neg, state, rules


def _fmt(v):
    if v[0] == "s":
        return '"' + v[1].replace("\\", "\\\\").replace('"', '\\"') + '"'
    return str(v[1])


def run(source, stdin, max_steps):  # noqa: ARG001 -- no input
    """Return ``ok``, ``err`` or ``cap`` and the tape printed at a halt."""
    try:
        pos, neg, state, rules = _parse(source)
    except _Err:
        return ("err", "")
    tape = dict(pos)
    for k, v in neg.items():
        # Decision: `-[...]` ends at -1 (the page's halting counter).
        tape[k - len(neg)] = v
    zero = ("n", 0)
    head = 0
    steps = 0
    while True:
        rl = rules.get(state)
        if rl is None:
            break
        cur = tape.get(head, zero)
        matches = [r for r in rl if r[0] == cur]
        if not matches:
            break
        if len(matches) > 1:
            return ("err", "")
        if steps >= max_steps:
            return ("cap", "")
        _, w, mv, ns = matches[0]
        tape[head] = w
        head += 1 if mv == "R" else -1 if mv == "L" else 0
        state = ns
        steps += 1
    ks = [k for k, v in tape.items() if v != zero]
    if not ks:
        return ("ok", "[]")
    cells = (_fmt(tape.get(k, zero)) for k in range(min(ks), max(ks) + 1))
    return ("ok", "[" + ",".join(cells) + "]")


_SYMBOLS = ["0", "1", "2", '"1"', '"a\\"b"', '""', '"x,|}"']


def programs(seed, count, examples):
    """Yield random machines over every construct, and examples with one change."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.15:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice('A{}[]|,"1 R-L#')
            yield "".join(code), ""
        else:
            yield _machine(rng), ""


def _machine(rng):
    states = ["A", "B", "_c1"][: rng.randint(1, 3)]
    symbols = _SYMBOLS[: rng.randint(2, 7)]
    lines = [f"set state {rng.choice(states)}"]
    for side in ("", "-"):
        if rng.random() < 0.7:
            cells = ",".join(rng.choice(symbols) for _ in range(rng.randint(1, 6)))
            lines.append(f"set tape {side}[{cells}]")
    for s in states:
        rules = [
            f"{y},{rng.choice(symbols)},{rng.choice('RRLLZ')},"
            + rng.choice([*states, *states, "End"])
            for y in symbols
            if rng.random() < 0.8 or y == symbols[0]
        ]
        lines.append(s + "{" + "|".join(rules) + "}")
    if rng.random() < 0.4:
        rng.shuffle(lines)
    if rng.random() < 0.2:
        lines.insert(rng.randrange(len(lines)), rng.choice(["# c {", "(* a\n b *)"]))
    code = "!!DTM\n" + "\n".join(lines)
    if rng.random() < 0.1:
        i = rng.randrange(len(code))
        code = code[:i] + rng.choice(["", *'A{}[]|,"1 R']) + code[i + 1 :]
    return code
