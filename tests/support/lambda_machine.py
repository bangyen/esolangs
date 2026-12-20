"""Two-counter machines as one closed lambda term, for functional languages.

A counter is a Scott numeral: applied to ``s`` and ``z``, 0 is ``z i`` with ``i``
the identity, and ``n + 1`` is ``s n``.  A stack of :mod:`tests.support.two_stacks`
is applied to ``s``, ``t`` and ``z`` for a 1, a 0 and the bottom.  Each test hands
over a function, so the term also runs under call by value.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from tests.support.counter_machine import Machine
from tests.support.two_stacks import has_stacks

#: A name, ``(name, body)`` for an abstraction, or ``[function, argument]``.
type Term = str | tuple[str, Term] | list[Term]

_I: Term = ("x", "x")
ZERO: Term = ("s", ("z", ["z", _I]))
EMPTY: Term = ("s", ("t", ("z", ["z", _I])))


def apply(function: Term, *arguments: Term) -> Term:
    for argument in arguments:
        function = [function, argument]
    return function


def _successor(term: Term) -> Term:
    return ("s", ("z", ["s", term]))


def _pushed(term: Term, bit: int) -> Term:
    return ("s", ("t", ("z", ["s" if bit else "t", term])))


def lower(
    machine: Machine,
    start: Sequence[int],
    halt: Term,
    write: Callable[[str, Term], Term] | None = None,
) -> Term:
    """Return the term, whose free names are those in ``halt`` and the digits.

    A state is a function of the counters ``a`` and ``b``.  ``write(digit, go)``
    prints and goes on; without it a digit is applied to a counter, which it
    prints for and returns.
    """
    count = len(machine) + 1

    def go(state: int, first: Term, second: Term) -> Term:
        # ``u`` applied to itself gives the table, which a selector picks from.
        choose: Term = f"x{state}"
        for index in reversed(range(count)):
            choose = (f"x{index}", choose)
        return apply("u", "u", choose, first, second)

    states: list[Term] = []
    for op, arg, *to in machine:
        counters: list[Term] = ["a", "b"]

        def then(state: int, value: Term, arg: int = arg) -> Term:
            return go(state, value, "b") if arg == 0 else go(state, "a", value)

        body: Term
        if op == "out" and write:
            body = write(str(arg), go(to[0], "a", "b"))
        elif op == "out":
            body = go(to[0], [str(arg), "a"], "b")
        elif op == "inc":
            body = then(to[0], _successor(counters[arg]))
        elif op == "push":
            body = then(to[0], _pushed(counters[arg], to[1]))
        elif op == "pop":
            some: list[Term] = [("n", then(state, "n")) for state in to[:2]]
            body = apply(counters[arg], *some, ("n", then(to[2], EMPTY)))
        else:
            more = ("n", then(to[0], "n"))
            body = apply(counters[arg], more, ("n", then(to[1], ZERO)))
        states.append(("a", ("b", body)))
    states.append(("a", ("b", halt)))
    table: Term = ("u", ("p", apply("p", *states)))
    values: list[Term] = []
    for value in start:
        counter = EMPTY if has_stacks(machine) else ZERO
        for _ in range(value):
            counter = _successor(counter)
        values.append(counter)
    first = go(0, *values)
    return [("u", first), table]


def _free(term: Term) -> frozenset[str]:
    if isinstance(term, str):
        return frozenset((term,))
    if isinstance(term, tuple):
        return _free(term[1]) - {term[0]}
    return _free(term[0]) | _free(term[1])


def combinators(term: Term, *, strict: bool = False) -> Term:
    """Return an equal term over the names ``S``, ``K`` and ``I``, without binders.

    ``strict`` is for call by value: nothing that waits for an argument, such
    as an endless state or a print, then runs before it comes.
    """

    def names(term: Term) -> bool:
        """Return whether a part uses a variable, which are in lower case."""
        return any(name[0].islower() for name in _free(term))

    def abstract(name: str, body: Term) -> Term:
        if body == name:
            return "I"
        if name not in _free(body) and not (
            strict and isinstance(body, list) and names(body)
        ):
            return ["K", body]
        assert isinstance(body, list)
        function, argument = body
        if not strict and argument == name and name not in _free(function):
            return function
        return apply("S", abstract(name, function), abstract(name, argument))

    if isinstance(term, str):
        return term
    if isinstance(term, list):
        return [combinators(part, strict=strict) for part in term]
    return abstract(term[0], combinators(term[1], strict=strict))


def spell(term: Term, names: dict[str, str], join: Callable[[str, str], str]) -> str:
    """Write a term without binders, with ``join`` for an application."""
    if isinstance(term, str):
        return names[term]
    assert isinstance(term, list)
    return join(spell(term[0], names, join), spell(term[1], names, join))
