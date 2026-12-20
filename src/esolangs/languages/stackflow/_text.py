"""Spelling shared by StackFlow's diagrams and its stored table."""

from collections.abc import Iterator
from itertools import count, product

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.template import InputSlot
from esolangs.languages.stackflow.descriptor import PAIR

INPUT = InputSlot(1, PAIR)
#: Printable names other than the leaves `0`/`1`, the halt symbol `h` and
#: the template's slot character; backquotes and backslashes cannot appear
#: in a symbol.
POOL = [c for c in map(chr, range(33, 127)) if c not in f"`\\01h{TEMPLATE_CHAR}"]


def symbols() -> Iterator[str]:
    yield from POOL
    for width in count(2):
        for chars in product(POOL, repeat=width):
            yield "".join(chars)


def define(
    number: int, contents: list[str | InputSlot], rules: list[str]
) -> list[str | InputSlot]:
    head = f"Stack {number}"
    parts: list[str | InputSlot] = [f"{head}\n{'-' * len(head)}\n\nInitial contents:"]
    for item in contents:
        parts += [" `", item, "`"] if isinstance(item, InputSlot) else [f" `{item}`"]
    return [*parts, "\n\nRules:\n\n" + "\n".join(f"* {rule}" for rule in rules)]


def collapse(sub: str) -> str:
    """A constant subtable as its one bit, its leaf's name."""
    return sub[0] if sub.count(sub[0]) == len(sub) else sub


def input_runs(used: list[int]) -> list[list[int]]:
    """One run per read input, with the ignored inputs just below it."""
    runs: list[list[int]] = []
    below: list[int] = []
    for i in range(used[0], used[-1] + 1) if used else ():
        if i in used:
            runs.append([*below, i])
            below = []
        else:
            below.append(i)
    return runs
