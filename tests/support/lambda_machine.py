"""Two-counter machines as one closed lambda term, for functional languages.

A stack of :mod:`tests.support.two_stacks` is applied to ``s``, ``t`` and ``z``.  It is
``s`` of the rest for a 1, ``t`` of it for a 0, and ``z i`` at the bottom, with ``i``
the identity.  Each test hands over a function, so the term also runs under call by
value.  A counter is a stack of 1s.
"""

from __future__ import annotations

from collections.abc import Callable

from tests.support.counter_machine import Machine
from tests.support.two_stacks import as_stacks

#: A name, ``(name, body)`` for an abstraction, or ``[function, argument]``.
type Term = str | tuple[str, Term] | list[Term]

_I: Term = ("x", "x")
EMPTY: Term = ("s", ("t", ("z", ["z", _I])))


def apply(function: Term, *arguments: Term) -> Term:
    for argument in arguments:
        function = [function, argument]
    return function


def _pushed(term: Term, bit: int) -> Term:
    return ("s", ("t", ("z", ["s" if bit else "t", term])))


def lower(
    machine: Machine,
    start: tuple[int, int],
    halt: Term,
    write: Callable[[str, Term], Term] | None = None,
    *,
    fix: Callable[[Term], Term] | None = None,
) -> Term:
    """Return the term, whose free names are those in ``halt`` and the digits.

    A state is a function of the stacks ``a`` and ``b``.  ``write(digit, go)``
    prints and goes on; without it a digit is applied to a stack, which it
    prints for and returns.

    By default a table of the states is given to itself.  Where a copied argument
    is not evaluated once for all, it gains a wrapper a step.  ``fix`` is for those:
    it returns the fixed point of one step, a function of the next ones: ``chained``.
    """
    machine = as_stacks(machine, start)
    count = len(machine) + 1

    def go(state: int, first: Term, second: Term) -> Term:
        # The selector picks from the table, which is ``u`` applied to itself.
        choose: Term = f"x{state}"
        for index in reversed(range(count)):
            choose = (f"x{index}", choose)
        table: Term = "u" if fix else ["u", "u"]
        return apply(table, choose, first, second)

    states: list[Term] = []
    for op, arg, *to in machine:
        stacks: list[Term] = ["a", "b"]

        def then(state: int, value: Term, arg: int = arg) -> Term:
            return go(state, value, "b") if arg == 0 else go(state, "a", value)

        body: Term
        if op == "out" and write:
            body = write(str(arg), go(to[0], "a", "b"))
        elif op == "out":
            body = go(to[0], [str(arg), "a"], "b")
        elif op == "push":
            body = then(to[0], _pushed(stacks[arg], to[1]))
        else:
            some: list[Term] = [("n", then(state, "n")) for state in to[:2]]
            body = apply(stacks[arg], *some, ("n", then(to[2], EMPTY)))
        states.append(("a", ("b", body)))
    states.append(("a", ("b", halt)))
    table: Term = ("u", ("p", apply("p", *states)))
    first = go(0, EMPTY, EMPTY)
    return [("u", first), fix(table) if fix else table]


def chained(step: Term) -> Term:
    """Return ``A A`` for ``A y = y (step . y)``, a fixed point of ``step``.

    ``y`` runs ``k`` steps and then ``A`` on ``step . y``, which runs ``k + 1``.  Each
    copy of ``step`` is used once a round, so no wrapper is taken off twice.
    """
    longer: Term = ("w", [step, ["y", "w"]])
    return [("x", ["x", "x"]), ("y", ["y", longer])]


#: A term without binders and its free names, kept so none is counted twice.
type _Node = tuple[str | tuple[_Node, _Node], frozenset[str]]


def _name(name: str) -> _Node:
    return name, frozenset((name,))


def _joined(function: _Node, argument: _Node) -> _Node:
    return (function, argument), function[1] | argument[1]


def _plain(node: _Node) -> Term:
    body = node[0]
    return body if isinstance(body, str) else [_plain(part) for part in body]


def combinators(term: Term, *, strict: bool = False) -> Term:
    """Return an equal term over the names ``S``, ``K`` and ``I``, without binders.

    ``strict`` is for call by value: nothing that waits for an argument, such
    as an endless state or a print, then runs before it comes.
    """

    def abstract(name: str, node: _Node) -> _Node:
        body, free = node
        if body == name:
            return _name("I")
        # Variables are in lower case.
        if name not in free and not (
            strict and isinstance(body, tuple) and any(n[0].islower() for n in free)
        ):
            return _joined(_name("K"), node)
        assert isinstance(body, tuple)
        function, argument = body
        if not strict and argument[0] == name and name not in function[1]:
            return function
        left = _joined(_name("S"), abstract(name, function))
        return _joined(left, abstract(name, argument))

    def without(term: Term) -> _Node:
        if isinstance(term, str):
            return _name(term)
        if isinstance(term, list):
            function, argument = term
            return _joined(without(function), without(argument))
        return abstract(term[0], without(term[1]))

    return _plain(without(term))


def spell(term: Term, names: dict[str, str], join: Callable[[str, str], str]) -> str:
    """Write a term without binders, with ``join`` for an application."""
    if isinstance(term, str):
        return names[term]
    assert isinstance(term, list)
    return join(spell(term[0], names, join), spell(term[1], names, join))
