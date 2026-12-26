"""Model ZTOALC L from https://esolangs.org/wiki/ZTOALC_L (195222).

A blind reader's copy (2026-12-21), written from the page alone; its own
judgment calls (line 1 is the pointer line, blank and missing lines do
nothing, new cells read 0, arrays are shared) are kept.  Three of our
readings are built in, none decided by the page:

* Decision "``lhs += rhs`` evaluates lhs's subscripts once": the copy
  evaluated them twice, so ``a[input] += 1`` read two characters.
* Input/output "a line reads every ``input`` it names, once each, in text
  order, before it runs": the copy read lazily, rhs before lhs.
* Errors "InputExhaustedError: a line names ``input`` at EOF": the copy
  read EOF as -1.  The model reports ``eof``.

The copy parsed a line only when it ran; ours rejects a malformed line at
load.  The page does not say; it is our Decision, which the copy does not
follow, so the test leaves out programs with a line the model's parser rejects.
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import random
import re

_TOK = re.compile(r"\s*(-?\d+|[A-Za-z_]\w*|\[|\])")
_RESERVED = {"input", "print", "jump", "if"}


def _tokenize(s):
    pos, out, s = 0, [], s.strip()
    while pos < len(s):
        m = _TOK.match(s, pos)
        if not m:
            raise SyntaxError(f"bad token in {s!r}")
        out.append(m.group(1))
        pos = m.end()
    return out


def _parse_expr(s):
    toks = _tokenize(s)
    i = 0

    def expr():
        nonlocal i
        if i >= len(toks):
            raise SyntaxError(f"unexpected end in {s!r}")
        t = toks[i]
        i += 1
        if t == "[":
            e = expr()
            if i >= len(toks) or toks[i] != "]":
                raise SyntaxError("missing ]")
            i += 1
            node = ("new", e)
        elif re.fullmatch(r"-?\d+", t):
            node = ("num", int(t))
        elif t == "input":
            node = ("input",)
        elif t in _RESERVED or t == "]":
            raise SyntaxError(f"unexpected {t!r}")
        else:
            node = ("var", t)
        while i < len(toks) and toks[i] == "[":
            i += 1
            e = expr()
            if i >= len(toks) or toks[i] != "]":
                raise SyntaxError("missing ]")
            i += 1
            node = ("idx", node, e)
        return node

    n = expr()
    if i != len(toks):
        raise SyntaxError(f"trailing tokens in {s!r}")
    return n


def _parse_line(line):
    line = line.strip()
    if not line:
        return None
    # Ours, from our Syntax: "its words separated by whitespace.  An
    # expression is one word".
    words = line.split()
    if not (
        (words[0] == "print" and len(words) == 2)
        or (words[:2] == ["jump", "if"] and len(words) == 3)
        or (len(words) == 3 and words[1] in ("=", "+=", "-="))
    ):
        raise SyntaxError(line)
    if line.startswith("print") and line[5:6].isspace():
        return ("print", _parse_expr(line[5:]))
    if line.startswith("jump"):
        rest = line[4:].lstrip()
        if rest.startswith("if") and rest[2:3].isspace():
            return ("jump", _parse_expr(rest[2:]))
        raise SyntaxError(line)
    k = line.find("=")
    if k < 0:
        raise SyntaxError(line)
    op = "="
    lhs_s = line[:k]
    if lhs_s.endswith("+") or lhs_s.endswith("-"):
        op = lhs_s[-1] + "="
        lhs_s = lhs_s[:-1]
    lhs = _parse_expr(lhs_s)
    if lhs[0] not in ("var", "idx"):
        raise SyntaxError(f"bad lhs in {line!r}")
    return ("assign", op, lhs, _parse_expr(line[k + 1 :]))


def _reads(node):
    """How many ``input`` atoms a parsed line names."""
    if node == ("input",):
        return 1
    if isinstance(node, tuple):
        return sum(_reads(part) for part in node)
    return 0


def _int(v):
    if not isinstance(v, int) or isinstance(v, bool):
        raise TypeError("expected integer")
    return v


class _CapError(Exception):
    pass


class _EOFError(Exception):
    pass


def run(source, stdin, max_steps):
    """Return ``ok``, ``err`` or ``cap`` and the characters printed."""
    out = []
    try:
        _run(source, stdin, max_steps, out)
    except _CapError:
        return "cap", "".join(out)
    except _EOFError:
        return "eof", "".join(out)
    except (ValueError, SyntaxError, TypeError, NameError, IndexError):
        return "err", "".join(out)
    return "ok", "".join(out)


def parses(source):
    """Whether the model's parser accepts line 1 and every later line."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    try:
        ok = int(lines[0].strip()) >= 1
        for line in lines[1:]:
            _parse_line(line)
    except (ValueError, SyntaxError):
        return False
    return ok


def _run(source, stdin, max_steps, out):
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    try:
        ip = int(lines[0].strip())
    except ValueError:
        raise ValueError("first line must be a positive integer") from None
    if ip < 1:
        raise ValueError("first line must be a positive integer")
    env, cache = {}, {}
    inp = [0]

    def ev(n):
        t = n[0]
        if t == "num":
            return n[1]
        if t == "input":
            if inp[0] >= len(stdin):
                return -1
            c = stdin[inp[0]]
            inp[0] += 1
            return ord(c)
        if t == "var":
            if n[1] not in env:
                raise NameError(n[1])
            return env[n[1]]
        if t == "new":
            size = _int(ev(n[1]))
            if size < 0:
                raise ValueError("negative size")
            return [0] * size
        a = ev(n[1])
        if not isinstance(a, list):
            raise TypeError("not an array")
        i = _int(ev(n[2]))
        if not 0 <= i < len(a):
            raise IndexError(i)
        return a[i]

    def place(n):
        """Return a getter and a setter for lvalue n (sub-expressions now)."""
        if n[0] == "var":
            return (lambda: ev(n)), lambda v: env.__setitem__(n[1], v)
        a = ev(n[1])
        if not isinstance(a, list):
            raise TypeError("not an array")
        i = _int(ev(n[2]))
        if not 0 <= i < len(a):
            raise IndexError(i)
        return (lambda: a[i]), lambda v: a.__setitem__(i, v)

    steps = 0
    while ip != 1:
        steps += 1
        if steps > max_steps:
            raise _CapError
        jumped = False
        if 1 <= ip <= len(lines) and ip != 1:
            ins = cache.get(ip, 0)
            if ins == 0:
                ins = cache[ip] = _parse_line(lines[ip - 1])
            # Ours: a line reads every input it names before it runs.
            if _reads(ins) > len(stdin) - inp[0]:
                raise _EOFError
            if ins is not None:
                k = ins[0]
                if k == "print":
                    v = _int(ev(ins[1]))
                    if not 0 <= v <= 127:
                        raise ValueError("print out of range")
                    out.append(chr(v))
                elif k == "jump":
                    if _int(ev(ins[1])) != 0:
                        ip += 1
                        jumped = True
                else:
                    _, op, lhs, rhs = ins
                    # Ours: lhs (once) before rhs, in text order.
                    get, put = place(lhs)
                    r = ev(rhs)
                    if op == "=":
                        put(r)
                    else:
                        r = _int(r)
                        cur = _int(get())
                        put(cur + r if op == "+=" else cur - r)
        if not jumped:
            ip = ip // 2 if ip % 2 == 0 else ip * 3 + 1


_WORDS = ["a", "b", "i", "0", "1", "2", "48", "49", "65", "-1", "input", "[3]"]
_WORDS += ["[50]", "a[i]", "a[0]", "a[1]", "b[2]", "[2][1]", "a[input]", "a[49]"]
_WORDS += ["b[a[0]]", "a[48][0]"]
_LHS = ["a", "b", "i", "a[i]", "a[0]", "b[1]", "a[input]", "a[48]", "b[input]"]
_SETUP = ["a = [50]", "b = [50]", "i = 1", "a[48] = b", "b[1] = 49"]


def programs(seed, count, examples):
    """Yield random programs, and examples with a character changed.

    The first lines the pointer's walk visits define a, b and i, so most
    random programs get past them.
    """
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(rng.choice("01") for _ in range(rng.randint(0, 6)))
        if rng.random() < 0.25:
            code = list(rng.choice(examples))
            code[rng.randrange(len(code))] = rng.choice(" \n01a[]=+-x")
            yield "".join(code), stdin
            continue
        start = rng.randint(2, 40)
        lines = {}
        for k in range(rng.randint(2, 16)):
            c = rng.random()
            if c < 0.15:
                lines[k] = ""
            elif c < 0.35:
                lines[k] = "print " + rng.choice(_WORDS)
            elif c < 0.5:
                lines[k] = "jump if " + rng.choice(_WORDS)
            else:
                op = rng.choice(["=", "+=", "-="])
                lines[k] = f"{rng.choice(_LHS)} {op} {rng.choice(_WORDS)}"
        ip, setup = start, _SETUP[: rng.randint(0, len(_SETUP))]
        while ip != 1 and setup:
            lines[ip - 2] = setup.pop(0)
            ip = ip // 2 if ip % 2 == 0 else 3 * ip + 1
        body = [lines.get(k, "") for k in range(max(lines) + 1)]
        yield "\n".join([str(start), *body]), stdin
