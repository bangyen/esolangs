"""Lazy combinator interpreter with Church-list I/O.

Yayimhere-like esolang II: the creature named
"you are all destined for eternal damnation" (aka greg) strikes back!

Syntax:
    A lowercase combinator is an atom. A caret applies the two expressions after
    it.

Execution:
    A step peels one application or contracts one head redex. Arguments are
    evaluated on demand, including the input list and the tail of the output.

Input/output:
    Bytes enter as positive Church numerals, byte plus one. EOF repeats
    numeral 257. Output uses the inverse mapping and stops at the first
    numeral at least 257. The standalone runner returns the excess as status.

Errors:
    ProgramError: missing operands, trailing expressions or illegal tokens.
    HaltError: a non-byte input character or a malformed output list or numeral.

Decisions:
    Whitespace is ignored. Text ports represent bytes as code points 0 through 255.
    Crazy J requires the receiver to leave the tail after EOF unevaluated.
    The result is applied to one output consumer, as Crazy J's reference
    interpreter does, so a result that needs a second argument to act as a
    list is an error: ``^^eii`` does not echo, though ``E I I L`` and ``L``
    are the same function.  An empty program is an error; Crazy J's empty
    identity belongs to its own syntax.
    The page's combinator table reduces as stated but for six rows: Q3 and F**
    state Q2's and R**'s results, numeral 2 is L's expression, and S, S' and
    phi do not reduce to theirs.
"""

from collections.abc import Mapping
from functools import partial
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import Completion, CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.persistent import CHUNK
from esolangs.runtime.source_hints import syntax_error


class _Node(NamedTuple):
    op: str
    first: int = 0
    second: int = 0
    payload: int = 0


_ARITY = {
    "a": 2,
    "e": 5,
    "h": 3,
    "i": 1,
    "m": 1,
    "r": 3,
    "y": 1,
    "input": 1,
    "numeral": 2,
    "pair": 2,
    "successor": 1,
}


def _parse(code: str) -> tuple[list[_Node], int]:
    nodes: list[_Node] = []
    terms: list[int] = []
    for position in range(len(code) - 1, -1, -1):
        token = code[position]
        if token.isspace():
            continue
        if token == "^" and len(terms) >= 2:
            node = _Node(token, terms.pop(), terms.pop())
        elif token in "aehimry":
            node = _Node(token)
        else:
            raise syntax_error(
                f"invalid token {token!r} at offset {position}",
                "use ^ with two operands and lowercase combinators",
            )
        terms.append(len(nodes))
        nodes.append(node)
    if len(terms) != 1:
        raise syntax_error("expected one expression", "supply one complete prefix term")
    return nodes, terms[0]


type _Reduction = int | tuple[_Reduction, _Reduction]


def _advance(op: str, args: tuple[int, ...], head: int) -> _Reduction:
    """Contract a head combinator using its existing graph references."""
    x = args[0]
    match op:
        case "i":
            return x
        case "m":
            return x, x
        case "y":
            return x, (head, x)
        case "a":
            return (x, args[1]), x
        case "e":
            y, z, w, v = args[1:]
            return (x, y), ((z, w), v)
        case "h":
            y, z = args[1:]
            return ((x, y), z), y
        case "r":
            y, z = args[1:]
            return (y, z), x
        case _:
            raise AssertionError(op)


_WORKSPACE_MODEL = WorkspaceModel(
    "yayimhere-like-ii-v1", ("graph", "head", "arguments", "forces", "tail", "input")
)


class _Machine:
    def __init__(self, code: str, io: IO) -> None:
        self._nodes, program = _parse(code)
        self._source_nodes = len(self._nodes)
        self._sealed: list[tuple[_Node, ...]] = []
        self.io = io
        self._bytes: list[int] = []
        self._args: list[int] = [self._add(_Node("input"))]
        self._pair = self._add(_Node("pair"))
        self._successor = self._add(_Node("successor"))
        self._zero = self._add(_Node("count"))
        self._args.insert(0, self._pair)
        self._head = program
        self._force: list[list[int]] = []
        self._tail: int | None = None
        self.exit_code: int | None = None

    def _add(self, node: _Node) -> int:
        self._nodes.append(node)
        return len(self._nodes) - 1

    def _graph(self) -> tuple[tuple[_Node, ...], ...]:
        # Share full chunks with the previous workspace sample.  Nodes are never
        # rewritten, so sealing waits for a sample instead of testing every add.
        tail = self._source_nodes + len(self._sealed) * CHUNK
        while tail + CHUNK <= len(self._nodes):
            self._sealed.append(tuple(self._nodes[tail : tail + CHUNK]))
            tail += CHUNK
        return (*self._sealed, tuple(self._nodes[tail:]))

    def _apply(self, *terms: int) -> int:
        function, *args = terms
        for arg in args:
            function = self._add(_Node("^", function, arg))
        return function

    @property
    def halted(self) -> bool:
        return self.exit_code is not None

    @property
    def ip(self) -> int:
        return self._head

    def snapshot(self) -> tuple[object, ...]:
        """Capture the graph, spine, pending numeral evaluation and input."""
        return (
            self._graph(),
            self._head,
            tuple(self._args),
            tuple(map(tuple, self._force)),
            self._tail,
            self.exit_code,
            tuple(self._bytes),
            self.io.progress(),
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture allocated reductions and the live evaluator registers."""
        return _WORKSPACE_MODEL.capture(
            graph=self._graph(),
            head=self._head,
            arguments=tuple(self._args),
            forces=tuple(map(tuple, self._force)),
            tail=self._tail,
            input=tuple(self._bytes),
        )

    def _input(self, index: int, consumer: int) -> int:
        if index == len(self._bytes):
            try:
                byte = self.io.input_char()
                if byte > 255:
                    raise HaltError("input code point exceeds the byte range")
            except EOFError:
                byte = 256
            self._bytes.append(byte)
        byte = self._bytes[index]
        head = self._add(_Node("numeral", payload=byte + 1))
        tail = self._add(_Node("input", payload=index + (byte != 256)))
        return self._apply(consumer, head, tail)

    def _store(self, term: _Reduction) -> int:
        if isinstance(term, int):
            return term
        left, right = term
        if not isinstance(left, int):
            left = self._store(left)
        if not isinstance(right, int):
            right = self._store(right)
        nodes = self._nodes
        nodes.append(_Node("^", left, right))
        return len(nodes) - 1

    def _receive(self, count: int) -> None:
        if self._args or self._tail is None:
            raise HaltError("expected a Church numeral")
        if self._force:
            self._args = self._force.pop()
            self._head = self._add(_Node("count", payload=count + 1))
        elif count >= 257:
            self.exit_code = count - 257
        elif count > 0:
            self.io.print_char(chr(count - 1))
            self._head = self._tail
            self._tail = None
            self._args.append(self._pair)
        else:
            raise HaltError("output numeral must be positive")

    def _contract(self, node: _Node, args: list[int]) -> None:
        op = node.op
        if op == "numeral":
            if args == [self._successor, self._zero]:
                # The receiver's private counter has no effects to replay.
                self._head = self._add(_Node("count", payload=node.payload))
            else:
                self._head = self._add(_Node("repeat", args[0], args[1], node.payload))
        elif op == "pair":
            if self._args or self._tail is not None:
                raise HaltError("expected an output list cell")
            head, self._tail = args
            self._head = self._apply(head, self._successor, self._zero)
        elif op == "successor":
            if self._tail is None:
                raise HaltError("invalid output list")
            self._force.append(self._args)
            self._args = []
            self._head = args[0]
        else:
            self._head = self._store(_advance(op, tuple(args), self._head))

    def step(self) -> None:
        """Advance a single lazy machine transition."""
        if self.halted:
            return
        node = self._nodes[self._head]
        if node.op == "^":
            self._args.append(node.second)
            self._head = node.first
        elif node.op == "repeat":
            rest = (
                self._add(node._replace(payload=node.payload - 1))
                if node.payload > 1
                else node.second
            )
            self._head = self._apply(node.first, rest)
        elif node.op == "count":
            self._receive(node.payload)
        else:
            arity = _ARITY[node.op]
            if len(self._args) < arity:
                raise HaltError("incomplete output list or Church numeral")
            if node.op == "input":
                self._head = self._input(node.payload, self._args[-1])
                self._args.pop()
            else:
                self._contract(node, [self._args.pop() for _ in range(arity)])


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind a fresh lazy machine to each port."""
    code = require_text_source(source, options, "Yayimhere-like esolang II")
    return RuntimePlan(partial(_Machine, code), partial(_execute, code))


def _execute(code: str, io: IO) -> CompletionReport:
    return drive(_Machine(code, io), policy=Completion.HALTED)


def run(code: str, io: IO) -> int:
    """Write the output and return the Church terminator's exit status."""
    machine = _Machine(code, io)
    drive(machine, policy=Completion.HALTED)
    assert machine.exit_code is not None
    return machine.exit_code


if __name__ == "__main__":
    script_main(run)
