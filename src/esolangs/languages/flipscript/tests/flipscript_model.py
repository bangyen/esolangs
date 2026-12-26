"""Model Flipscript from https://esolangs.org/wiki/Flipscript (188418).

A blind reader's copy (2026-12-25), written from the page alone.  It
already shared four of our Decisions: after a flip the next line is the
neighbour in the new direction, each ``input`` reads one line with EOF an
error, ``decay(k)`` runs the first ``k`` encounters and a failed guard is
no encounter, and ``||``/``&&`` evaluate every comparison.  Two more are
built in: a num is an IEEE double (non-finite is an error) and ``%`` keeps
the dividend's sign, and a ``num`` input line may carry surrounding
whitespace.  One model fix: an assignment without a type is an error, as
the page says, where the copy let the brainfuck example's untyped lines
reassign.  Four readings of ours that no Decision names are built in too,
each marked "not a named Decision": the modifiers are checked before the
guard, one space follows the type, an input is read before the target is
resolved, and a ``num`` input may be ``+1``, ``2.`` or ``.5``.
"""

# ruff: noqa: C901 -- the blind copy keeps its one loop.

import math
import random
import re

__all__ = ["run"]


class FlipError(Exception):
    pass


class FlipEOFError(Exception):
    pass


NAME_RE = re.compile(r"[A-Z]+")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")
MATH_OPS = "+-*/%"
CMP_OPS = ["$!=", "$=", "==", "!=", ">=", "<=", ">", "<"]


def fmt_num(x):
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float) and math.isfinite(x) and x == int(x):
        return str(int(x))
    return repr(x)


def norm(x):
    if isinstance(x, float) and math.isfinite(x) and x == int(x):
        return int(x)
    return x


def split_top(text, seps):
    """Split text at separators occurring outside string literals and parens.
    seps: list of separator strings (longest first). Returns list of pieces and
    list of separators found."""
    pieces, found = [], []
    depth, i, cur, n = 0, 0, [], len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = text.find('"', i + 1)
            if j < 0:
                raise FlipError("unterminated string")
            cur.append(text[i : j + 1])
            i = j + 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth < 0:
                raise FlipError("unbalanced )")
        if depth == 0:
            hit = None
            for s in seps:
                if text.startswith(s, i):
                    hit = s
                    break
            if hit is not None:
                pieces.append("".join(cur))
                found.append(hit)
                cur = []
                i += len(hit)
                continue
        cur.append(c)
        i += 1
    if depth != 0:
        raise FlipError("unbalanced (")
    pieces.append("".join(cur))
    return pieces, found


class Machine:
    def __init__(self, stdin):
        self.vars = {}  # name -> (type, value)
        self.inp = stdin
        self.ipos = 0

    def read_line(self):
        if self.ipos >= len(self.inp):
            raise FlipEOFError()
        j = self.inp.find("\n", self.ipos)
        if j < 0:
            line = self.inp[self.ipos :]
            self.ipos = len(self.inp)
        else:
            line = self.inp[self.ipos : j]
            self.ipos = j + 1
        return line.removesuffix("\r")

    # ---- names -------------------------------------------------------
    def resolve_name(self, text):
        """text is NAME or NAME(numexpr); returns full name."""
        m = NAME_RE.match(text)
        if not m:
            raise FlipError("bad name")
        base = m.group(0)
        rest = text[m.end() :]
        if rest == "":
            return base
        if not (rest.startswith("(") and rest.endswith(")")):
            raise FlipError("bad name")
        inner = rest[1:-1]
        # make sure the parens are one matched pair
        split_top(rest, [])
        depth = 0
        for k, c in enumerate(rest):
            if c == '"':
                raise FlipError("string in index")
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0 and k != len(rest) - 1:
                    raise FlipError("bad name")
        v = self.eval_expr(inner)
        if isinstance(v, str):
            raise FlipError("string index")
        return base + fmt_num(v)

    # ---- expressions -------------------------------------------------
    def eval_operand(self, tok):
        if tok == "":
            raise FlipError("missing operand")
        if tok[0] == '"':
            if len(tok) < 2 or tok[-1] != '"' or '"' in tok[1:-1]:
                raise FlipError("bad string")
            return tok[1:-1]
        if NUM_RE.fullmatch(tok):
            # Our Decision: a num is an IEEE double.
            return float(tok)
        name = self.resolve_name(tok)
        if name not in self.vars:
            raise FlipError("undefined variable " + name)
        return self.vars[name][1]

    def eval_expr(self, text):
        # no spaces allowed outside string literals
        pieces, ops = split_top(text, list(MATH_OPS))
        for p in pieces:
            if any(ch.isspace() for ch in re.sub(r'"[^"]*"', "", p)):
                raise FlipError("space in expression")
        acc = self.eval_operand(pieces[0])
        for op, p in zip(ops, pieces[1:], strict=True):
            b = self.eval_operand(p)
            if isinstance(acc, str) or isinstance(b, str):
                raise FlipError("math on string")
            acc = self.arith(acc, op, b)
        return acc

    @staticmethod
    def arith(a, op, b):
        try:
            if op == "+":
                r = a + b
            elif op == "-":
                r = a - b
            elif op == "*":
                r = a * b
            elif op == "/":
                if b == 0:
                    raise FlipError("division by zero")
                if isinstance(a, int) and isinstance(b, int) and a % b == 0:
                    r = a // b
                else:
                    r = a / b
            else:
                if b == 0:
                    raise FlipError("modulo by zero")
                if isinstance(a, int) and isinstance(b, int):
                    r = abs(a) % abs(b)
                    if a < 0:
                        r = -r
                else:
                    r = math.fmod(a, b)
        except OverflowError:
            raise FlipError("overflow") from None
        # Our Decision: a num is an IEEE double; a non-finite one is an error.
        if not math.isfinite(r):
            raise FlipError("overflow")
        return r

    def eval_cond(self, text):
        pieces, ops = split_top(text, ["||", "&&"])
        acc = self.eval_cmp(pieces[0])
        for op, p in zip(ops, pieces[1:], strict=True):
            b = self.eval_cmp(p)
            acc = (acc or b) if op == "||" else (acc and b)
        return acc

    def eval_cmp(self, text):
        sides, ops = split_top(text, CMP_OPS)
        if len(ops) != 1:
            raise FlipError("bad comparison")
        op = ops[0]
        a = self.eval_expr(sides[0])
        b = self.eval_expr(sides[1])
        if op in ("$=", "$!="):
            if not (isinstance(a, str) and isinstance(b, str)):
                raise FlipError("string operator on num")
            return (a == b) if op == "$=" else (a != b)
        if isinstance(a, str) or isinstance(b, str):
            raise FlipError("num operator on string")
        return {
            "==": a == b,
            "!=": a != b,
            ">": a > b,
            "<": a < b,
            ">=": a >= b,
            "<=": a <= b,
        }[op]

    def eval_whole(self, text):
        v = self.eval_expr(text)
        if isinstance(v, str) or v != int(v):
            raise FlipError("not a whole num")
        return int(v)

    # ---- statements --------------------------------------------------
    # Ours, not a named Decision (reported): one space after the type.
    ASSIGN_RE = re.compile(r"(?:(num|string) )?([A-Z].*?) *= *(.*)$")

    def assign(self, body):
        m = self.ASSIGN_RE.match(body)
        if not m:
            raise FlipError("unknown statement")
        typ, target, value = m.group(1), m.group(2), m.group(3)
        if value == "" or target == "":
            raise FlipError("bad assignment")
        if typ is None:
            # Page: "You must specify the type every time you assign or
            # reassign the variable"; the brainfuck example's untyped
            # lines are its own errors (our Decision).
            raise FlipError("type required")
        # Ours, not a named Decision (reported): an input is read before
        # the target's name is resolved or its type checked.
        if value == "input":
            line = self.read_line()
            if typ == "num":
                # Our Decision: a num line may carry surrounding whitespace.
                line = line.strip()
                # Ours, not a named Decision (reported): a sign "+", and
                # "2." or ".5", are numbers too.
                if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", line):
                    raise FlipError("input is not a num")
                v = float(line)
            else:
                v = line
        else:
            v = self.eval_expr(value)
            if (typ == "num") != (not isinstance(v, str)):
                raise FlipError("type mismatch")
        name = self.resolve_name(target)
        if name in self.vars and self.vars[name][0] != typ:
            raise FlipError("name used by other type")
        self.vars[name] = (typ, v)

    def output(self, inner):
        args, _ = split_top(inner, [","])
        out = []
        for a in args:
            if a == "new":
                out.append("\n")
            else:
                v = self.eval_expr(a)
                out.append(v if isinstance(v, str) else fmt_num(v))
        return "".join(out)


def parse_call(body, kw):
    """body like kw(...) -> inner text, or None."""
    if body.startswith(kw + "(") and body.endswith(")"):
        inner = body[len(kw) + 1 : -1]
        split_top("(" + inner + ")", [])  # balance check
        depth = 0
        whole = "(" + inner + ")"
        i = 0
        while i < len(whole):
            c = whole[i]
            if c == '"':
                i = whole.index('"', i + 1) + 1
                continue
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0 and i != len(whole) - 1:
                    return None
            i += 1
        return inner
    return None


START_RE = re.compile(r"start\((.*)\)$")


def run(source, stdin, max_steps):
    out = []
    try:
        lines = source.split("\n")
        lines = [ln.removesuffix("\r") for ln in lines]
        stripped = [ln.strip() for ln in lines]
        start = None
        for i, s in enumerate(stripped):
            if START_RE.match(s):
                start = i
                break
        if start is None:
            return ("err", "")
        sarg = START_RE.match(stripped[start]).group(1)
        if sarg not in ("0", "1"):
            return ("err", "")
        d = 1 if sarg == "0" else -1
        m = Machine(stdin)
        decay = {}
        pc = start
        steps = 0
        n = len(lines)
        while True:
            if pc < 0 or pc >= n:
                return ("ok", "".join(out))
            if steps >= max_steps:
                return ("cap", "".join(out))
            steps += 1
            raw = lines[pc]
            if len(raw) > 4000:
                raise FlipError("line too long")
            s = stripped[pc]
            nxt = pc + d
            if s == "":
                pc = nxt
                continue
            body = s
            mod_dir = None
            if body.startswith("up "):
                mod_dir, body = -1, body[3:].lstrip()
            elif body.startswith("down "):
                mod_dir, body = 1, body[5:].lstrip()
            had_mod = mod_dir is not None
            arg = None
            if body.startswith("decay("):
                # find matching paren
                depth, k = 0, 0
                while k < len(body):
                    if body[k] == "(":
                        depth += 1
                    elif body[k] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                if depth != 0 or k + 1 >= len(body) or body[k + 1] != " ":
                    raise FlipError("bad decay")
                arg = body[6:k]
                body = body[k + 1 :].lstrip()
                had_mod = True
            # Ours, not a named Decision (reported): the modifiers are
            # checked before the up/down guard, so a guarded start or a
            # misordered modifier fails even while its guard does.
            if (
                body.startswith("up ")
                or body.startswith("down ")
                or body.startswith("decay(")
            ):
                raise FlipError("bad modifier order")
            if had_mod and START_RE.match(body):
                raise FlipError("start with modifier")
            if mod_dir is not None and mod_dir != d:
                pc = nxt
                continue
            if arg is not None:
                if pc not in decay:
                    v = m.eval_expr(arg)
                    if isinstance(v, str) or v != int(v):
                        raise FlipError("decay needs whole num")
                    decay[pc] = int(v)
                left = decay[pc]
                decay[pc] = left - 1
                if left < 1:
                    pc = nxt
                    continue
            # statements
            if START_RE.match(body):
                if had_mod:
                    raise FlipError("start with modifier")
                if START_RE.match(body).group(1) not in ("0", "1"):
                    raise FlipError("bad start")
            elif body == "stop":
                return ("ok", "".join(out))
            elif body.startswith("jump "):
                j = m.eval_whole(body[5:])
                if j < 1:
                    raise FlipError("jump must be positive")
                nxt = pc + d * j
            elif parse_call(body, "flip") is not None:
                if m.eval_cond(parse_call(body, "flip")):
                    d = -d
                    nxt = pc + d
            elif parse_call(body, "output") is not None:
                out.append(m.output(parse_call(body, "output")))
            else:
                m.assign(body)
            pc = nxt
    except FlipEOFError:
        return ("eof", "".join(out))
    except FlipError:
        return ("err", "".join(out))
    except (
        RecursionError,
        ValueError,
        IndexError,
        OverflowError,
        ZeroDivisionError,
        TypeError,
        MemoryError,
    ):
        return ("err", "".join(out))


_NAMES = ["A", "B", "I", "S", "A(I)", "A(1)", "A(I+1)"]


def programs(seed, count, examples):
    """Yield random line programs, and examples with a line changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(
            rng.choice(
                [
                    "0\n",
                    "1\n",
                    "0\n",
                    "1\n",
                    "x\n",
                    " 1 \n",
                    "+1\n",
                    ".5\n",
                    "2.\n",
                    "-1\n",
                ]
            )
            for _ in range(rng.randint(0, 5))
        )
        if rng.random() < 0.25:
            lines = rng.choice(examples).split("\n")
            lines[rng.randrange(len(lines))] = _line(rng)
            yield "\n".join(lines), stdin
        elif rng.random() < 0.3:
            yield "\n".join(_loop(rng)), stdin
        else:
            lines = [_line(rng) for _ in range(rng.randint(1, 9))]
            lines.insert(
                rng.randint(0, len(lines)),
                f"start({rng.choice('0011')}" + ")"
                if rng.random() < 0.97
                else "start(2)",
            )
            yield "\n".join(lines), stdin


def _loop(rng):
    """The page's array idiom around random lines; some never end."""
    body = [_line(rng) for _ in range(rng.randint(0, 4))]
    bound = rng.choice(["I<3", "I<5", "I>0-1", "I!=2.5", "B<3"])
    return [
        "start(0)",
        "num I = 0",
        "up flip(1==1)",
        *body,
        "down num I = I+1",
        f"flip({bound})",
        *[_line(rng) for _ in range(rng.randint(0, 2))],
    ]


def _operand(rng):
    return rng.choice(["0", "1", "2", "3", "1.5", "0.25", "10", *_NAMES, '"a"'])


def _expr(rng):
    text = _operand(rng)
    for _ in range(rng.choices([0, 1, 2, 3], [4, 4, 2, 1])[0]):
        text += rng.choice("+-*/%" if rng.random() < 0.95 else " ") + _operand(rng)
    return text


def _cond(rng):
    text = ""
    for k in range(rng.choices([1, 2, 3], [6, 3, 1])[0]):
        if k:
            text += rng.choice(["||", "&&"])
        op = rng.choice(["==", "!=", ">", "<", ">=", "<=", "$=", "$!="])
        text += _expr(rng) + op + _expr(rng)
    return text


def _statement(rng):
    kind = rng.choices(range(9), [6, 2, 2, 4, 5, 2, 1, 1, 1])[0]
    if kind == 0:
        value = "input" if rng.random() < 0.3 else _expr(rng)
        return f"num {rng.choice(_NAMES)} = {value}"
    if kind == 1:
        value = "input" if rng.random() < 0.4 else rng.choice(['"a"', '"b"', "S"])
        return f"string {rng.choice(['S', 'T', 'A'])} = {value}"
    if kind == 2:
        return f"{rng.choice(_NAMES)} = {_expr(rng)}"
    if kind == 3:
        items = [
            rng.choice([_expr(rng), "new", '"x"']) for _ in range(rng.randint(1, 3))
        ]
        return "output(" + ",".join(items) + ")"
    if kind == 4:
        return f"flip({_cond(rng)})"
    if kind == 5:
        return "jump " + rng.choice(["1", "2", "3", "0", "1.5", "I", _expr(rng)])
    if kind == 6:
        return "stop"
    if kind == 7:
        return rng.choice(["", "  ", "junk", "start(0)", "num X=1"])
    return rng.choice(["output(1 + 2)", "num  A = 1", "upstop", "output()"])


def _line(rng):
    text = _statement(rng)
    if rng.random() < 0.2:
        text = f"decay({rng.choice(['0', '1', '2', '3', 'I', '1.5'])}) " + text
    if rng.random() < 0.35:
        text = rng.choice(["up ", "down "]) + text
    return text
