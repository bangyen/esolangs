"""Model Q-BAL from https://esolangs.org/wiki/Q-BAL (152296), a stub.

Its specification is the archived copy the page links:
https://web.archive.org/web/20190426013530/https://mirrors.talideon.com/articles/qbal/
A blind reader's copy (2026-12-25), written from that specification alone.

It already shared most of our Decisions: declarations are lines and a
function block is one line, the operators are "^ \\ / | + -" one level
each, ``/`` and ``|`` truncate, an empty bare source moves nothing, EOF is
an error, a whole queue sent to ``'out`` ends its line, the main ``;``
emptied inside a function ends the run, ``'in``/``'out`` stay stdin and
stdout inside a function, and a literal attaches its top.  Built in from
our Decisions: multi-number ``in``/``out`` assignment is an error.  One
model fix: writing to ``in`` is an error even when nothing moves.

Built in from readings of ours that no Decision names, each marked "not a
named Decision" (reported): ``in`` reads one line holding a signed
integer, a statement reads its source before it resolves its
destination, a line for ``'out`` with a non-character prints none of it,
and a program counter topped past the end ends its frame whatever other
threads it holds.  ``ours_wrong`` names the runs where ours breaks the
specification (a line below 1, a bare ``F name``, the GCD rule's excess);
the test leaves them out.
"""

# ruff: noqa: C901 -- the blind copy keeps its long loops.

import contextlib
import copy
import random
import re


class QBalError(Exception):
    pass


class QEofError(Exception):
    pass


class QCapError(Exception):
    pass


class UnwindError(Exception):
    def __init__(self, depth):
        Exception.__init__(self)
        self.depth = depth


class Stmt:
    """A statement held as an element of an instruction queue."""

    def __init__(self, text, ast=None):
        self.text = text
        self.ast = ast

    def __deepcopy__(self, memo):
        return self


class QObj:
    def __init__(self, typ, items=None):
        self.typ = typ
        self.items = [] if items is None else items


class FObj:
    def __init__(self, typ, name, code):
        self.typ = typ
        self.name = name
        self.code = QObj("Q", code)
        self.inq = QObj("Q" + typ[1:])
        self.outq = QObj("Q" + typ[1:])
        self.qm = QObj("Q")  # its own static ? queue


class Dev:
    def __init__(self, kind):
        self.kind = kind  # 'in', "'in", 'out', "'out"


# ---------------------------------------------------------------- lexer
_SIMPLE = re.compile(r"->|<-|==|<=|=<|>=|=>|!=|[=<>!+\-/\\|^(){},;*#&@~:$%?]")
TYPE_RE = re.compile(r"^F?Q*X?$")


def tokenize(s):
    toks = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c.isdigit():
            j = i
            while j < n and s[j].isdigit():
                j += 1
            toks.append(("num", int(s[i:j])))
            i = j
            continue
        if c == '"':
            j = s.find('"', i + 1)
            if j < 0:
                raise QBalError("unterminated string")
            toks.append(("str", s[i + 1 : j]))
            i = j + 1
            continue
        if c == "[":
            depth, j = 0, i
            while j < n:
                if s[j] == "[":
                    depth += 1
                elif s[j] == "]":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if j >= n:
                raise QBalError("unterminated [")
            toks.append(("stmt", s[i + 1 : j].strip()))
            i = j + 1
            continue
        if c == "'":
            m = re.match(r"'(in|out)(\?)?(?![A-Za-z0-9_])", s[i:])
            if not m:
                raise QBalError("bad ' name")
            toks.append(("id", m.group(0)))
            i += len(m.group(0))
            continue
        if c.isalpha() or c == "_":
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", s[i:])
            name = m.group(0)
            i += len(name)
            if name in ("in", "out") and i < n and s[i] == "?":
                name += "?"
                i += 1
            toks.append(("id", name))
            continue
        m = _SIMPLE.match(s, i)
        if not m:
            raise QBalError(f"bad character {c!r}")
        toks.append(("op", m.group(0)))
        i = m.end()
    return toks


# ---------------------------------------------------------------- parser
CMP = ("==", "<", ">", "<=", "=<", ">=", "=>", "!=")
LEVELS = ["-", "+", "|", "/", "\\"]  # lowest .. highest, then ^
PREFIX = ("*", "#", "&", "@", "~", ":", "$", "%")


class Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def isop(self, *ops):
        k, v = self.peek()
        return k == "op" and v in ops

    def expr(self):
        a = self.level(0)
        while self.isop(*CMP):
            op = self.take()[1]
            a = ("bin", op, a, self.level(0))
        return a

    def level(self, k):
        if k == len(LEVELS):
            return self.power()
        a = self.level(k + 1)
        while self.isop(LEVELS[k]):
            self.take()
            a = ("bin", LEVELS[k], a, self.level(k + 1))
        return a

    def power(self):
        a = self.unary()
        if self.isop("^"):
            self.take()
            return ("bin", "^", a, self.power())
        return a

    def unary(self):
        if self.isop("!"):
            self.take()
            return ("not", self.unary())
        if self.isop("-"):
            self.take()
            return ("neg", self.unary())
        return self.primary()

    def primary(self):
        k, v = self.peek()
        if k == "num":
            self.take()
            return ("num", v)
        if k == "str":
            self.take()
            return ("lit", [ord(ch) for ch in v], "Q", [])
        if k == "stmt":
            self.take()
            return ("stmt", v)
        if self.isop("("):
            self.take()
            e = self.expr()
            if not self.isop(")"):
                raise QBalError("missing )")
            self.take()
            return e
        if self.isop("{"):
            val = self.literal()
            return ("lit", val, "Q" * (_depth(val) + 1), [])
        pre = []
        while self.isop(*PREFIX):
            pre.append(self.take()[1])
        k, v = self.peek()
        if pre and (k == "str" or self.isop("{")) and not set(pre) - set("*$%"):
            lit = self.primary()
            return (*lit[:3], pre)
        if k == "id" or (k == "op" and v in (";", "?")):
            self.take()
            return ("ref", v, pre)
        raise QBalError("expected operand")

    def literal(self):
        self.take()  # {
        out = []
        if self.isop("}"):
            self.take()
            return out
        while True:
            if self.isop("{"):
                out.append(self.literal())
            else:
                neg = False
                if self.isop("-"):
                    self.take()
                    neg = True
                k, v = self.take()
                if k != "num":
                    raise QBalError("bad literal queue element")
                out.append(-v if neg else v)
            if self.isop(","):
                self.take()
                continue
            if self.isop("}"):
                self.take()
                return out
            raise QBalError("bad literal queue")


def _depth(val):
    d = 0
    for x in val:
        if isinstance(x, list):
            d = max(d, 1 + _depth(x))
    return d


def parse_expr_toks(toks):
    if not toks:
        return None
    p = Parser(toks)
    e = p.expr()
    if p.i != len(toks):
        raise QBalError("trailing tokens")
    return e


def parse_stmt(text):
    toks = tokenize(text)
    if not toks:
        raise QBalError("empty statement")
    if (
        len(toks) >= 2
        and toks[0][0] == "id"
        and toks[1][0] == "id"
        and TYPE_RE.match(toks[0][1])
        and toks[0][1] not in ("", "X")
    ):
        typ, name = toks[0][1], toks[1][1]
        if name in ("in", "out", "code") or name.startswith("'") or name.endswith("?"):
            raise QBalError("cannot declare a predefined name")
        init = None
        if len(toks) > 2:
            if toks[2] != ("op", "="):
                raise QBalError("bad declaration")
            init = parse_expr_toks(toks[3:])
            return ("decl", typ, name, True, init, None)
        return ("decl", typ, name, False, None, None)
    depth = 0
    arrows, eqs = [], []
    for idx, (k, v) in enumerate(toks):
        if k != "op":
            continue
        if v in "({":
            depth += 1
        elif v in ")}":
            depth -= 1
        elif depth == 0 and v in ("->", "<-"):
            arrows.append(idx)
        elif depth == 0 and v == "=":
            eqs.append(idx)
    if len(arrows) == 1 and not eqs:
        a = arrows[0]
        left = parse_expr_toks(toks[:a])
        right = parse_expr_toks(toks[a + 1 :])
        if toks[a][1] == "->":
            return ("attach", left, right)
        return ("attach", right, left)
    if len(eqs) == 1 and not arrows:
        a = eqs[0]
        return ("assign", parse_expr_toks(toks[:a]), parse_expr_toks(toks[a + 1 :]))
    raise QBalError("statement is neither declaration, attachment nor assignment")


def strip_comment(line):
    out, inq = [], False
    for ch in line:
        if ch == '"':
            inq = not inq
        if ch == "`" and not inq:
            break
        out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------- runtime
class Frame:
    def __init__(self, code, func, qm):
        self.pc = QObj("Q", [1])
        self.code = code
        self.func = func
        self.qm = qm
        self.scope = {}


def suffix(a, b):
    if len(a) == 1 and len(b) == 1:
        return 1  # Q and F are both "of numbers" at length one
    n = 0
    while n < min(len(a), len(b)):
        x, y = a[-1 - n], b[-1 - n]
        if x == y or "X" in (x, y):
            n += 1
        else:
            break
    return n


class Interp:
    def __init__(self, stdin, max_steps):
        self.inp = stdin
        self.pos = 0
        self.out = []
        self.steps = 0
        self.max_steps = max_steps
        self.frames = []
        self.low_line = self.unclosed = self.excess = False
        self.eol = parse_stmt(";+1 -> ;")
        self.stdin = Dev("in")
        self.cstdin = Dev("'in")
        self.stdout = Dev("out")
        self.cstdout = Dev("'out")

    # ---------------- loading
    def load(self, source):
        macros = []
        lines = []
        for raw in source.split("\n"):
            line = strip_comment(raw.rstrip("\r"))
            if not line.strip():
                continue
            if line.startswith("."):
                m = re.match(r"\.([A-Za-z]) (.*)$", line)
                if not m:
                    raise QBalError("bad directive")
                d, par = m.group(1), m.group(2).strip()
                if d == "M":
                    parts = par.split(None, 1)
                    if len(parts) != 2:
                        raise QBalError("bad macro")
                    macros.append(
                        (
                            re.compile(
                                r"(?<![A-Za-z0-9_'])"
                                + re.escape(parts[0])
                                + r"(?![A-Za-z0-9_?])"
                            ),
                            parts[1],
                        )
                    )
                elif d == "P":
                    self.eol = parse_stmt(self.macro(par, macros))
                else:
                    raise QBalError("unsupported directive ." + d)
                continue
            lines.append(self.macro(line, macros))
        items, _, _ = self.block(lines, 0, inside=False)
        return items

    @staticmethod
    def macro(line, macros):
        for rx, rep in macros:
            line = rx.sub(lambda _m, rep=rep: rep, line)
        return line

    def block(self, lines, i, *, inside):
        items = []
        while i < len(lines):
            t = lines[i].strip()
            if t == "F":
                if inside:
                    return items, i + 1, True
                raise QBalError("stray F")
            ast = parse_stmt(t)
            i += 1
            if ast[0] == "decl" and ast[1].startswith("F") and not ast[3]:
                try:
                    body, j, closed = self.block(lines, i, inside=True)
                except QBalError:
                    closed = False
                if closed:
                    ast = (*ast[:5], body)
                    i = j
                else:
                    self.unclosed = True
                    ast = (*ast[:5], [])
            items.append(Stmt(t, ast))
        return items, i, False

    # ---------------- I/O devices
    def write(self, s):
        self.out.append(s)

    def read_char(self, *, peek=False):
        if self.pos >= len(self.inp):
            raise QEofError()
        c = self.inp[self.pos]
        if not peek:
            self.pos += 1
        return ord(c)

    def read_num(self, *, peek=False):
        # Ours, not a named Decision (reported): ``in`` reads one line
        # holding a signed decimal integer, not a whitespace-cut token.
        pos = self.pos
        line = self.read_line()
        if peek:
            self.pos = pos
        if not re.fullmatch(r"[+-]?\d+", line.strip()):
            raise QBalError("input is not a number")
        return int(line)

    def read_line(self):
        if self.pos >= len(self.inp):
            raise QEofError()
        j = self.inp.find("\n", self.pos)
        if j < 0:
            line, self.pos = self.inp[self.pos :], len(self.inp)
        else:
            line, self.pos = self.inp[self.pos : j], j + 1
        return line.rstrip("\r")

    def dev_pop(self, d, *, peek):
        if d.kind == "in":
            return self.read_num(peek=peek)
        if d.kind == "'in":
            return self.read_char(peek=peek)
        raise QBalError("out can only be a destination")

    def dev_whole(self, d):
        if d.kind == "in":
            # Our Decision: multi-number ``in`` assignment is raised.
            raise QBalError("multi-number input")
        if d.kind == "'in":
            return [ord(c) for c in self.read_line()]
        raise QBalError("out can only be a destination")

    def dev_put(self, d, v):
        if d.kind == "out":
            self.write(str(self.num(v)) + "\n")
        elif d.kind == "'out":
            v = self.num(v)
            if not 0 <= v < 0x110000:
                raise QBalError("not a character")
            self.write(chr(v))
        else:
            raise QBalError("in can only be a source")

    def dev_line(self, d, lst):
        if d.kind == "out":
            # Our Decision: multi-number ``out`` assignment is raised.
            raise QBalError("multi-number output")
        if d.kind == "'out":
            # Ours, not a named Decision (reported): a line with a
            # non-character prints none of it.
            for v in lst:
                if not 0 <= self.num(v) < 0x110000:
                    raise QBalError("not a character")
            for v in lst:
                self.dev_put(d, v)
            self.write("\n")
        else:
            raise QBalError("in can only be a source")

    @staticmethod
    def num(v):
        if isinstance(v, bool) or not isinstance(v, int):
            raise QBalError("not a number")
        return v

    # ---------------- names
    def resolve(self, node):
        _, name, pre = node
        ups = pre.count(":")
        k = len(self.frames) - 1 - ups
        if k < 0:
            raise QBalError("no outer level")
        fr = self.frames[k]
        if name == ";":
            obj = fr.pc
        elif name == "code":
            obj = fr.code
        elif name == "?":
            obj = fr.qm
        elif name in ("in", "out"):
            if fr.func is None:
                obj = self.stdin if name == "in" else self.stdout
            else:
                obj = fr.func.inq if name == "in" else fr.func.outq
        elif name in ("'in", "'out"):
            obj = self.cstdin if name == "'in" else self.cstdout
        elif name.endswith("?"):
            if not fr.qm.items:
                raise QBalError("variable I/O used while ? is null")
            if fr.qm.items[0] != 0:
                raise QBalError("unknown device handle")
            obj = {
                "in?": self.stdin,
                "out?": self.stdout,
                "'in?": self.cstdin,
                "'out?": self.cstdout,
            }[name]
        else:
            obj = None
            for j in range(k, -1, -1):
                if name in self.frames[j].scope:
                    obj = self.frames[j].scope[name]
                    break
            if obj is None:
                raise QBalError("undeclared name " + name)
        inner = list(reversed(pre))  # inside -> outside
        if "~" in inner:
            if not isinstance(obj, FObj):
                raise QBalError("~ applied to a non-function")
            obj = obj.code
        ovr = [p for p in inner if p in "&@"]
        flags = {
            "pres": "*" in pre,
            "up": pre.count("$") - pre.count("%"),
            "count": "#" in pre,
        }
        typ = "Q" if isinstance(obj, Dev) else obj.typ
        return obj, typ, ovr, flags

    def nav(self, obj, typ, target, side, ovr):
        """Walk down to the queue whose type has length `target`."""
        ovr = list(ovr)
        last = None
        cur, t, call = obj, typ, None
        while True:
            if isinstance(cur, Dev):
                if len(t) != target:
                    raise QBalError("type mismatch")
                return ("dev", cur, None)
            if isinstance(cur, FObj):
                final = len(t) == target
                if ovr:
                    last = ovr.pop(0)
                    use_in = last == "&"
                else:
                    use_in = final and side == "dst"
                    if use_in:
                        call = cur
                lst = (cur.inq if use_in else cur.outq).items
                t = "Q" + t[1:]
            elif isinstance(cur, QObj):
                lst = cur.items
            else:
                lst = cur
            if not isinstance(lst, list):
                raise QBalError("type mismatch")
            if len(t) == target:
                return ("list", lst, call)
            if len(t) < target:
                raise QBalError("type mismatch")
            if ovr:
                o = last = ovr.pop(0)
            else:
                o = last or "@"
            if not lst:
                if side != "dst":
                    return ("none", None, None)
                lst.append([])
            cur = lst[-1] if o == "&" else lst[0]
            if not isinstance(cur, list):
                raise QBalError("type mismatch")
            t = t[1:]

    # ---------------- expressions
    @staticmethod
    def is_move(node):
        return node[0] in ("lit", "stmt") or (node[0] == "ref" and "#" not in node[2])

    def source(self, node):
        if node[0] == "lit":
            pre = node[3]
            return (
                QObj(node[2], copy.deepcopy(node[1])),
                node[2],
                [],
                {
                    "pres": "*" in pre,
                    "up": pre.count("$") - pre.count("%"),
                    "count": False,
                },
            )
        return self.resolve(node)

    def scalar(self, node):
        k = node[0]
        if k == "num":
            return node[1]
        if k == "neg":
            return -self.num(self.scalar(node[1]))
        if k == "not":
            return 1 if self.num(self.scalar(node[1])) == 0 else 0
        if k == "stmt":
            raise QBalError("arithmetic on a statement")
        if k == "bin":
            a = self.num(self.scalar(node[2]))
            b = self.num(self.scalar(node[3]))
            return arith(node[1], a, b)
        obj, typ, ovr, fl = self.source(node)
        if fl["count"]:
            w, lst, _ = self.nav(obj, typ, len(typ), "src", ovr)
            if w == "dev":
                raise QBalError("# of an I/O queue")
            return 0 if w == "none" else len(lst)
        if len(typ) > 1:
            self.excess = True
        w, lst, _ = self.nav(obj, typ, 1, "src", ovr)
        if w == "dev":
            return self.dev_pop(lst, peek=fl["pres"])
        if w == "none" or not lst:
            raise QBalError("popped an empty queue")
        return self.num(lst[0] if fl["pres"] else lst.pop(0))

    # ---------------- statements
    def exec_stmt(self, ast):
        k = ast[0]
        if k == "attach":
            self.attach(ast[1], ast[2])
        elif k == "assign":
            self.assign(ast[1], ast[2])
        else:
            self.declare(ast)

    def declare(self, ast):
        _, typ, name, has_init, init, body = ast
        fr = self.frames[-1]
        if typ.startswith("F"):
            fr.scope[name] = FObj(typ, name, list(body or []))
        else:
            fr.scope[name] = QObj(typ)
        if has_init:
            self.assign(("ref", name, []), init)

    def dest(self, node):
        if node[0] != "ref" or "#" in node[2] or "*" in node[2]:
            raise QBalError("destination is not a queue")
        found = self.resolve(node)
        # Spec: "in can only be a source and out can only be a
        # destination", whether or not anything moves.
        if isinstance(found[0], Dev) and found[0].kind in ("in", "'in"):
            raise QBalError("in can only be a source")
        return found

    def dest_after(self, dst, src, *, line):
        """Ours, not a named Decision (reported): the source is read first."""
        try:
            return self.dest(dst)
        except QBalError:
            if src is not None and not self.is_move(src):
                self.scalar(src)
            elif src is not None and src[0] == "ref":
                obj = self.resolve(src)[0]
                if isinstance(obj, Dev) and obj.kind in ("in", "'in"):
                    if line:
                        self.dev_whole(obj)
                    else:
                        self.dev_pop(obj, peek="*" in src[2])
            raise

    def attach(self, src, dst):
        if dst is None:
            if src is None:
                return
            if self.is_move(src):
                obj, typ, ovr, fl = self.source(src)
                if src[0] == "stmt" or not typ:
                    return
                w, lst, _ = self.nav(obj, typ, len(typ), "src", ovr)
                if w == "dev":
                    self.dev_pop(lst, peek=fl["pres"])
                elif w == "list" and lst and not fl["pres"]:
                    lst.pop(0)
            else:
                self.scalar(src)
            return
        dobj, dtyp, dovr, _ = self.dest_after(dst, src, line=False)
        item = None
        g = 0
        if src is None:
            pass
        elif not self.is_move(src):
            item = self.scalar(src)
            if len(dtyp) > 1:
                self.excess = True
        elif src[0] == "stmt":
            item = Stmt(src[1])
        else:
            obj, typ, ovr, fl = self.source(src)
            lo = min(len(typ), len(dtyp))
            g = max(0, min(lo, min(suffix(typ, dtyp), lo - 1) + fl["up"]))
            if len(typ) - g > 1 or len(dtyp) - g > 1:
                self.excess = True
            if g < len(typ):
                w, lst, _ = self.nav(obj, typ, g + 1, "src", ovr)
                if w == "dev":
                    item = self.dev_pop(lst, peek=fl["pres"])
                elif w == "list" and lst:
                    item = copy.deepcopy(lst[0]) if fl["pres"] else lst.pop(0)
            else:
                w, lst, _ = self.nav(obj, typ, g, "src", ovr)
                if w == "dev":
                    item = self.dev_whole(lst)
                elif w == "list":
                    item = copy.deepcopy(lst)
                    if not fl["pres"]:
                        del lst[:]
                else:
                    item = []
        if item is None:
            if isinstance(dobj, FObj) and not dovr:
                self.call(dobj)
            return
        if g < len(dtyp):
            w, lst, call = self.nav(dobj, dtyp, g + 1, "dst", dovr)
            if w == "dev":
                self.dev_put(lst, item)
            else:
                lst.append(item)
        else:
            w, lst, call = self.nav(dobj, dtyp, g, "dst", dovr)
            if not isinstance(item, list):
                raise QBalError("type mismatch")
            if w == "dev":
                self.dev_line(lst, item)
            else:
                lst.extend(item)
        if call is not None:
            self.call(call)

    def assign(self, dst, src):
        if dst is None:
            return  # '= x': no use whatever
        dobj, dtyp, dovr, _ = self.dest_after(dst, src, line=True)
        if (
            src is not None
            and src[0] == "ref"
            and not src[2]
            and isinstance(dobj, FObj)
            and not dovr
        ):
            sobj = self.resolve(src)[0]
            if isinstance(sobj, FObj) and sobj.typ == dobj.typ:
                dobj.code.items[:] = list(sobj.code.items)
                dobj.inq.items[:] = copy.deepcopy(sobj.inq.items)
                dobj.outq.items[:] = copy.deepcopy(sobj.outq.items)
                return
        if src is None:
            g, val = len(dtyp), []
        elif not self.is_move(src) or src[0] == "stmt":
            v = Stmt(src[1]) if src[0] == "stmt" else self.scalar(src)
            val = [v]
            g = max(0, min(suffix("Q", dtyp), 1))
        else:
            obj, typ, ovr, fl = self.source(src)
            lo = min(len(typ), len(dtyp))
            g = max(0, min(lo, min(suffix(typ, dtyp), lo) + fl["up"]))
            if len(typ) > g or len(dtyp) > g:
                self.excess = True
            if g == 0:
                w, lst, _ = self.nav(obj, typ, 1, "src", ovr)
                if w == "dev":
                    val = self.dev_pop(lst, peek=True)
                elif w == "list" and lst:
                    val = copy.deepcopy(lst[0])
                else:
                    return
            else:
                w, lst, _ = self.nav(obj, typ, g, "src", ovr)
                if w == "dev":
                    val = self.dev_whole(lst)
                elif w == "list":
                    val = copy.deepcopy(lst)
                else:
                    val = []
        if g == 0:
            w, lst, call = self.nav(dobj, dtyp, 1, "dst", dovr)
            if w == "dev":
                self.dev_put(lst, val)
            elif lst:
                lst[0] = val
            else:
                lst.append(val)
        else:
            w, lst, call = self.nav(dobj, dtyp, g, "dst", dovr)
            if w == "dev":
                self.dev_line(lst, val)
            else:
                lst[:] = val
        if call is not None:
            self.call(call)

    # ---------------- execution
    def call(self, f):
        if len(self.frames) > 150:
            raise QBalError("function nesting too deep")
        self.frames.append(Frame(f.code, f, f.qm))
        try:
            self.run_frame(len(self.frames) - 1)
        finally:
            self.frames.pop()

    def run_frame(self, k):
        fr = self.frames[k]
        while True:
            pcl = fr.pc.items
            if not pcl:
                return
            top = pcl[0]
            if isinstance(top, bool) or not isinstance(top, int):
                raise QBalError("program counter is not a line number")
            code = fr.code.items
            if top > len(code):
                # Ours, not a named Decision (reported): a top past the
                # end ends the frame (the program, or a call), whatever
                # other threads ``;`` holds.
                return
            self.steps += 1
            if self.steps > self.max_steps:
                raise QCapError()
            todo = [self.eol]
            if top < 1:
                self.low_line = True
            if top >= 1:  # line 0 (or below) holds no command
                item = code[top - 1]
                if not isinstance(item, Stmt):
                    raise QBalError("instruction is not a statement")
                if item.ast is None:
                    item.ast = parse_stmt(item.text)
                todo.insert(0, item.ast)
            for stmt in todo:
                try:
                    self.exec_stmt(stmt)
                except UnwindError as u:
                    if u.depth < k:
                        raise
                for j in range(k + 1):
                    if not self.frames[j].pc.items:
                        if j < k:
                            raise UnwindError(j)
                        return
                # end-of-line statement runs only while ; is non-null


def arith(op, a, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "\\":
        return a * b
    if op in ("/", "|"):
        if b == 0:
            raise QBalError("division by zero")
        q = abs(a) // abs(b)
        if (a < 0) != (b < 0):
            q = -q
        return q if op == "/" else a - q * b
    if op == "^":
        if b < 0:
            raise QBalError("negative exponent")
        if abs(a) > 1 and b > 100000:
            raise QBalError("exponent too large")
        return a**b
    return int(
        {
            "==": a == b,
            "<": a < b,
            ">": a > b,
            "<=": a <= b,
            "=<": a <= b,
            ">=": a >= b,
            "=>": a >= b,
            "!=": a != b,
        }[op]
    )


def run(source, stdin="", max_steps=100000):
    """Return ``ok``, ``err``, ``eof`` or ``cap`` and the output."""
    return _run(source, stdin, max_steps)[:2]


def ours_wrong(source, stdin, max_steps):
    """Name the spec reading our interpreter breaks on this run, if any.

    ``line 0``: a program counter tops a line below 1, which ours raises
    on; the spec's ``0 -> ;`` "will reset program execution to the
    beginning".  ``unclosed F``: an ``F name`` declaration with no closing
    ``F``, which ours raises on; the spec declares a function as
    ``F func_name``.  ``excess``: types the GCD rule says leave "the excess
    ... on the top of the queue", which ours raises on.
    """
    it = _run(source, stdin, max_steps)[2]
    if it.unclosed:
        return "unclosed F"
    if it.low_line:
        return "line 0"
    return "excess" if it.excess else None


def _run(source, stdin, max_steps):
    it = Interp(stdin, max_steps)
    out = it.out
    try:
        code = it.load(source)
        it.frames.append(Frame(QObj("Q", code), None, QObj("Q")))
        with contextlib.suppress(UnwindError):
            it.run_frame(0)
        return "ok", "".join(out), it
    except QEofError:
        return "eof", "".join(out), it
    except QCapError:
        return "cap", "".join(out), it
    except QBalError:
        return "err", "".join(out), it
    except (RecursionError, MemoryError, Exception):
        return "err", "".join(out), it


_Q = ["x", "y", "z"]


def programs(seed, count, examples):
    """Yield random line programs, and examples with a line changed."""
    rng = random.Random(seed)
    for _ in range(count):
        stdin = "".join(
            rng.choice(["0\n", "1\n", "0\n", "1\n", "-2\n", "ab\n", "\n"])
            for _ in range(rng.randint(0, 5))
        )
        if rng.random() < 0.25:
            lines = rng.choice(examples).split("\n")
            lines[rng.randrange(len(lines))] = _line(rng)
            yield "\n".join(lines), stdin
        elif rng.random() < 0.3:
            yield "\n".join(_function(rng)), stdin
        else:
            head = [
                f"Q {v}" + rng.choice(["", " = {1,2}", " = {0}", " = {3,0,5}"])
                for v in _Q
                if rng.random() < 0.8
            ]
            yield (
                "\n".join([*head, *(_line(rng) for _ in range(rng.randint(1, 7)))]),
                stdin,
            )


def _function(rng):
    """A function block on queue ``x`` and a few calls of it."""
    body = [
        rng.choice(
            [
                "in -> out",
                "in + 1 -> out",
                "*in -> x",
                "x \\ in -> out",
                "in -> :x",
                ":x -> out",
                "; ->",
                ":; ->",
                "in -> :out",
                "Q x",
                "x -> out",
                "#in -> out",
            ]
        )
        for _ in range(rng.randint(1, 3))
    ]
    calls = [
        rng.choice(
            [
                "1 -> f",
                "2 -> f",
                "in -> f",
                "-> f",
                "f -> out",
                "f -> x",
                "x -> f",
                "#f -> out",
                "1 -> &f",
                "@f -> out",
                "x -> out",
                "$x -> f",
                "f = g",
            ]
        )
        for _ in range(rng.randint(1, 5))
    ]
    return ["Q x = {1,2}", "F f", *body, "F", *calls]


def _atom(rng):
    return rng.choice(
        [
            "0",
            "1",
            "2",
            "3",
            "in",
            "in",
            "'in",
            *_Q,
            *_Q,
            "*x",
            "#y",
            "{4,5}",
            "(x != 0)",
            ";",
            "*;",
        ]
    )


def _expr(rng):
    text = _atom(rng)
    for _ in range(rng.choices([0, 1, 2], [5, 3, 1])[0]):
        text += rng.choice([" + ", " - ", " \\ ", " / ", " | ", " ^ ", " == ", " < "])
        text += _atom(rng)
    return text


def _line(rng):
    kind = rng.choices(range(8), [6, 2, 3, 3, 2, 1, 1, 1])[0]
    if kind == 0:
        return f"{_expr(rng)} -> {rng.choice([*_Q, 'out', 'out', chr(39) + 'out'])}"
    if kind == 1:
        return f"{rng.choice(_Q)} = {rng.choice([*_Q, chr(39) + 'in', '{1,2,3}', ''])}"
    if kind == 2:
        return f"; - {rng.randint(1, 3)} \\ ({_expr(rng)}) -> ;"
    if kind == 3:
        return f"; + {rng.randint(1, 2)} \\ ({_expr(rng)}) -> ;"
    if kind == 4:
        return rng.choice(["; ->", f"{rng.choice(_Q)} ->", f"-> {rng.choice(_Q)}"])
    if kind == 5:
        return rng.choice(["$x -> 'out", "'out = x", "$y -> x"])
    if kind == 6:
        return rng.choice([f"Q {rng.choice(_Q)}", "QQ w", "F f"])
    return rng.choice(
        [
            "0 -> ;",
            "2 -> ;",
            "9 -> ;",
            "; =",
            "x <- 1",
            "out -> x",
            "x -> in",
            "junk junk",
        ]
    )
