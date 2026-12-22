"""A Jumpless Language model written from the wiki page alone (blind audit, 2026-12-22).

The page leaves two calls open, each a switch here: whether ``Copy`` accepts
an absolute length (its Turing-machine runner needs it; the latest prose
forbids it) and whether a relative ``Argument`` adds to a ``|`` notation.
``run`` returns ``(kind, output)``: kind is ok, err, eof or cap.
"""

import re

_LIT = re.compile(r"(r)?(\|*)(\*)?([+-])?([0-9]+)\Z")
_ARITY = {
    "Input": 1,
    "Output": 1,
    "Move": 1,
    "Set": 2,
    "Toggle": 1,
    "Copy": 3,
    "Argument": 3,
    "None": 0,
    "Halt": 0,
}


class _PageError(Exception):
    """The page's Runtime Error, or source the page gives no meaning."""


class _EndOfInputError(Exception):
    pass


class _HaltedError(Exception):
    pass


def _parse_arg(tok):
    m = _LIT.match(tok)
    if not m:
        return tok  # invalid text; only an error if evaluated
    r, bars, star, sign, digits = m.groups()
    n = -int(digits) if sign == "-" else int(digits)
    return (bool(r), len(bars), bool(star), n)


def _parse_source(source):
    prog = {}
    for k, line in enumerate(source.split("\n"), 1):
        toks = line.split()
        if not toks or (toks[0] == "None" and len(toks) == 1):
            continue
        prog[k] = (toks[0], [_parse_arg(t) for t in toks[1:]])
    return prog


class _Run:
    def __init__(self, source, stdin, strict_copy, add_to_notation):
        self.prog = _parse_source(source)
        self.mem = {}
        self.ptr = 0
        self.pc = 1
        self.stdin = stdin
        self.inp = 0
        self.out = []
        self.strict_copy = strict_copy
        self.add_to_notation = add_to_notation

    def cell(self, a):
        return self.mem.get(a, (0, False))  # (number, relative)

    def addr(self, v):
        n, rel = v
        return self.ptr + n if rel else n

    def ev(self, a):
        if not isinstance(a, tuple) or a[0]:
            raise _PageError
        _, bars, star, n = a
        v = (n, not star)
        for _ in range(bars):
            v = self.cell(self.addr(v))
        return v

    def cellof(self, a):
        return self.addr(self.ev(a))

    def inst(self, a):
        n, rel = self.ev(a)
        i = self.pc + n if rel else n
        if i <= 0:
            raise _PageError
        return i

    def step(self):
        name, args = self.prog.get(self.pc, ("None", []))
        if name not in _ARITY or len(args) != _ARITY[name]:
            raise _PageError
        getattr(self, "do_" + name.lower())(*args)
        self.pc += 1

    def do_none(self):
        pass

    def do_halt(self):
        raise _HaltedError

    def do_input(self, p):
        a = self.cellof(p)
        if self.inp >= len(self.stdin):
            raise _EndOfInputError
        self.mem[a] = (ord(self.stdin[self.inp]), False)
        self.inp += 1

    def do_output(self, p):
        n, rel = self.cell(self.cellof(p))
        if rel or n < 0 or n > 0x10FFFF or 0xD800 <= n < 0xE000:
            raise _PageError
        self.out.append(chr(n))

    def do_move(self, p):
        self.ptr = self.cellof(p)

    def do_set(self, p, x):
        a = self.cellof(p)
        xn, xrel = self.ev(x)
        cn, crel = self.cell(a)
        self.mem[a] = (cn + xn, crel) if xrel else (xn, False)

    def do_toggle(self, p):
        a = self.cellof(p)
        n, rel = self.cell(a)
        self.mem[a] = (n, not rel)

    def do_copy(self, i, j, length):
        i, j = self.inst(i), self.inst(j)
        ln, lrel = self.ev(length)
        if ln < 0 or (self.strict_copy and not lrel):
            raise _PageError
        snap = [self.prog.get(j + t) for t in range(ln)]
        for t, s in enumerate(snap):
            if s is None:
                self.prog.pop(i + t, None)
            else:
                self.prog[i + t] = (s[0], list(s[1]))

    def do_argument(self, i, p, x):
        i = self.inst(i)
        pn, prel = self.ev(p)
        target = self.prog.get(i)
        if prel or target is None or not 1 <= pn <= len(target[1]):
            raise _PageError
        targs = target[1]
        if isinstance(x, tuple) and x[0]:
            targs[pn - 1] = (False, x[1], x[2], x[3])
            return
        xn, xrel = self.ev(x)
        if not xrel:
            targs[pn - 1] = (False, 0, True, xn)
            return
        old = targs[pn - 1]
        if not isinstance(old, tuple) or old[0]:
            raise _PageError
        if old[1] and not self.add_to_notation:
            raise _PageError
        targs[pn - 1] = (False, old[1], old[2], old[3] + xn)


def run(source, stdin, max_steps, *, strict_copy=True, add_to_notation=False):
    machine = _Run(source, stdin, strict_copy, add_to_notation)
    try:
        for _ in range(max_steps):
            if machine.pc > max(machine.prog, default=0):
                break  # only None forever
            machine.step()
    except _PageError:
        return ("err", "".join(machine.out))
    except _EndOfInputError:
        return ("eof", "".join(machine.out))
    except _HaltedError:
        return ("ok", "".join(machine.out))
    return ("cap", "".join(machine.out))
