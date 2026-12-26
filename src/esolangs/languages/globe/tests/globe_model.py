"""Model Globe from https://esolangs.org/wiki/Globe (165023).

A blind reader's copy (2026-12-10), written from the page alone.  Our
Decisions are its own readings too: a circumstance given twice, by sugar or
not, is an error; the counter passing 255 aborts; the swap after ``?``
covers symbol and state rules; blank lines are skipped and a rule line's
surrounding spaces dropped.  One Decision is built in: ``?`` reading a
character above 255 aborts (the copy kept its low byte); the page has ``?``
read "one byte" and is silent on anything wider.
"""

# ruff: noqa: C901 -- the blind copy keeps its long parser and loop.

import random
import re

SUBS = "₀₁₂₃₄₅₆₇₈₉"
MAXLEN = 20_000_000


class _Error(Exception):
    pass


def _cased(c):
    return c.isalpha() and c.lower() != c.upper()


def _name(s, i):
    """Parse letter+subscripts at s[i:]; return (name, next) or raise."""
    if i >= len(s) or not _cased(s[i]):
        raise _Error("name")
    j = i + 1
    while j < len(s) and s[j] in SUBS:
        j += 1
    return s[i:j], j


def _symbols(s):
    out = []
    i = 0
    while i < len(s):
        n, i = _name(s, i)
        out.append(n)
    return out


def _pattern(p):
    rx = ""
    for ch in p:
        if ch == "-":
            rx += "[^\\W\\d_]"
        elif ch == "₋":
            rx += "[" + SUBS + "]*"
        else:
            rx += re.escape(ch)
    return re.compile(rx)


def _parse(source):
    lines = []
    for raw_line in source.split("\n"):
        ln = raw_line.rstrip("\r")
        st = ln.lstrip(" \t")
        if st.startswith("#") or st.strip() == "":
            continue
        lines.append(ln)
    if not lines:
        raise _Error("empty")
    first = lines[0].strip()
    parts = first.split(" ")
    if len(parts) != 2 or any(c.isspace() for c in first.replace(" ", "")):
        raise _Error("first line")
    init = _symbols(parts[0])
    if not init:
        raise _Error("empty initial")
    if parts[1] == "$":
        istate = "$"
    else:
        istate, j = _name(parts[1], 0)
        if j != len(parts[1]):
            raise _Error("state")
    srules = {}  # (state, p) -> (target, cmds, ask)
    raw = []  # (pattern, explicit, q, sym, repl, odd)
    states = {istate}
    symbols = set(init)
    for line in lines[1:]:
        ln = line.strip()
        if any(c.isspace() for c in ln) or ln.count(":") < 1:
            raise _Error("rule")
        circ, repl = ln.split(":", 1)
        if ":" in repl:
            raise _Error("colon")
        # state part
        k = 0
        while k < len(circ) and circ[k] not in "01" and circ[k] != "$":
            k += 1
        if k >= len(circ) or circ[k] == "$":
            raise _Error("circ")
        spat = circ[:k]
        q = int(circ[k])
        rest = circ[k + 1 :]
        sugar = "-" in spat or "₋" in spat
        if not sugar:
            _, j = _name(spat, 0)
            if j != len(spat):
                raise _Error("state")
        else:
            if not spat or not (_cased(spat[0]) or spat[0] == "-"):
                raise _Error("pattern")
            for ch in spat:
                if not (_cased(ch) or ch in SUBS or ch in "-₋"):
                    raise _Error("pattern")
            for ch in spat[1:]:
                if _cased(ch) or ch == "-":
                    raise _Error("pattern")
        if rest == "":
            if sugar:
                raise _Error("sugar on state rule")
            m = re.fullmatch(r"(\$|[^\W\d_][" + SUBS + r"]*)([+!]*)(\?)?", repl)
            if not m or (not _cased(m.group(1)[0]) and m.group(1) != "$"):
                raise _Error("state repl")
            key = (spat, q)
            if key in srules:
                raise _Error("dup")
            srules[key] = (m.group(1), m.group(2), bool(m.group(3)))
            states.add(spat)
            if m.group(1) != "$":
                states.add(m.group(1))
        else:
            sym, j = _name(rest, 0)
            if j != len(rest):
                raise _Error("sym")
            odd = None
            if repl.endswith("@1"):
                odd, repl = 1, repl[:-2]
            elif repl.endswith("@0"):
                odd, repl = 0, repl[:-2]
            body = _symbols(repl)
            symbols.add(sym)
            symbols.update(body)
            if not sugar:
                states.add(spat)
            raw.append((spat, sugar, q, sym, body, odd))
    # '$' as circumstance rejected above; check state rule on $ impossible.
    states.discard("$")
    srules2 = srules
    table = {}  # (state, q, sym) -> body
    odds = {}  # (state, sym) -> set of annotations
    for spat, sugar, q, sym, body, odd in raw:
        if sugar:
            rx = _pattern(spat)
            targets = [s for s in states if rx.fullmatch(s)]
        else:
            targets = [spat]
        for s in targets:
            key = (s, q, sym)
            if key in table:
                raise _Error("dup")
            table[key] = body
            odds.setdefault((s, sym), set()).add(odd)
    width = set()
    for (s, sym), a in odds.items():
        if 1 in a:
            if a != {1}:
                raise _Error("partial odd")
            width.add((s, sym))
    # '?' check
    for t, _, ask in srules2.values():
        if ask and t != "$":
            for sym in symbols:
                if (t, sym) in width:
                    raise _Error("? needs even")
    return init, istate, srules2, table, width


def run(source, stdin, max_steps):
    out = []
    try:
        init, state, srules, table, width = _parse(source)
    except _Error:
        return "err", ""
    except Exception:
        return "err", ""
    string = list(init)
    counter = 0
    skip = 0
    swap = False
    inpos = 0
    steps = 0
    while state != "$":
        if steps >= max_steps:
            return "cap", "".join(out)
        sw = 1 if swap else 0
        swap = False
        # parity
        par = 0
        for sy in string:
            if (state, sy) in width:
                par ^= 1
        r = srules.get((state, par ^ sw))
        new = []
        q = 0
        for sy in string:
            b = table.get((state, q ^ sw, sy))
            if b is None:
                new.append(sy)
            else:
                new.extend(b)
            if (state, sy) in width:
                q ^= 1
        if len(new) > MAXLEN:
            return "cap", "".join(out)
        string = new
        if r is not None:
            t, cmds, ask = r
            for c in cmds:
                if c == "+":
                    counter += 1
                    if counter > 255:
                        return "err", "".join(out)
                else:
                    out.append(chr(counter))
                    counter = 0
            if ask:
                if skip > 0:
                    skip -= 1
                elif inpos < len(stdin):
                    n = ord(stdin[inpos])
                    if n > 255:  # our Decision: a read above 255 aborts
                        return "err", "".join(out)
                    inpos += 1
                    skip = n
                    swap = True
            state = t
        steps += 1
    return "ok", "".join(out)


def programs(seed, count, examples):
    """Yield random programs over every rule form, and mutated examples."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(
            rng.choice("0011\x00\x01\x02\u012c") for _ in range(rng.randint(0, 12))
        )
        if rng.random() < 0.2:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice("AaB01:@?!+$- \n")
            yield "".join(code), stdin
        else:
            yield _program(rng), stdin


def _program(rng):
    states = ["A", "B", "C₁"][: rng.randint(1, 3)]
    symbols = ["a", "b", "c₂", "A"][: rng.randint(1, 4)]
    even = states[-1] if rng.random() < 0.5 else None  # where ? may lead
    lines = []
    for s in states:
        for y in symbols:
            odd = s != even and rng.random() < 0.5
            done = [k for k in "01" if rng.random() < 0.8] or (["0"] if odd else [])
            for k in done:
                body = "".join(
                    rng.choice(symbols) for _ in range(rng.choice([0, 1, 1, 1, 2]))
                )
                tag = "@1" if odd else rng.choice(["", "", "@0"])
                lines.append(f"{s}{k}{y}:{body}{tag}")
        for k in "01":
            if rng.random() < 0.93:
                t = rng.choice([*states, "$"])
                cmds = "".join(
                    rng.choice("++++++!") for _ in range(rng.choice([0, 0, 2, 6]))
                )
                ask = "?" if t in (even, "$") and rng.random() < 0.5 else ""
                lines.append(f"{s}{k}:{t}{cmds}{rng.choice(['', '!'])}{ask}")
    if rng.random() < 0.2:
        sugar = rng.choice(["-", "-₋", "A₋", "-₁", "C₋"])
        target = rng.choice([*symbols, "z"])
        lines.append(f"{sugar}{rng.choice('01')}{target}:{rng.choice(symbols)}")
    if rng.random() < 0.2:
        lines.insert(rng.randrange(len(lines) + 1), rng.choice(["# x", "  # y", ""]))
    if rng.random() < 0.5:
        rng.shuffle(lines)
    start = "".join(rng.choice(symbols) for _ in range(rng.randint(1, 5)))
    code = start + " " + states[0] + "\n" + "\n".join(lines)
    if rng.random() < 0.05:
        i = rng.randrange(len(code))
        code = code[:i] + rng.choice(["", *"AaB01:@?! "]) + code[i + 1 :]
    return code
