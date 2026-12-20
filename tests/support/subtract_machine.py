"""Two stacks of bits by subtraction, which turns a place in a program into a pointer.

An instruction takes one cell off another and jumps if the result is at most 0.  The
stacks take turns in the cells after the program.  A 1 is a 1 and a 0 a 2, over a 0 at
the bottom.
"""

from __future__ import annotations

from collections.abc import Callable

from tests.support.counter_machine import Machine

#: Takes the cell to take off, the one to take it from, and where to jump.
type Order = Callable[[int, int, int], tuple[int, int, int]]


def lower(
    machine: Machine,
    order: Order,
    write: Callable[[int], tuple[int, int]],
    *,
    held: bool = False,
) -> str:
    """Return the program; ``write`` gives what prints the character in a cell.

    If jumps are ``held``, an instruction names the cell that has the place to go to.
    """
    code: list[tuple[str | int, str | int, str, bool]] = []
    labels: dict[str, int] = {}

    def emit(take: str | int, off: str | int, to: str = "") -> None:
        code.append((take, off, to, False))

    def at(name: str, stack: int) -> str:
        """Make the operand of the instruction ``name`` the top of a stack."""
        emit(f"into {name}", f"into {name}")
        # The place is held as its negative, as it is taken off a 0.
        emit(f"place {stack}", f"into {name}")
        return name

    def on(name: str, value: str, to: str = "") -> None:
        labels[name] = len(code)
        emit(value, 0, to)

    for state, (op, arg, *to) in enumerate(machine):
        labels[f"s{state}"] = len(code)
        place = f"place {arg}"
        if op == "out":
            code.append((f"digit {arg}", 0, "", True))
        elif op == "push":
            emit("two", place)
            name = at(f"put {state}", arg)
            on(name, "-1" if to[1] else "-2")
        else:
            look, one, nought = (
                at(f"{kind} {state}", arg) for kind in ("look", "one", "two")
            )
            on(look, "zero", f"s{to[2]}")
            # Where either of these jumps it leaves a 0.
            on(one, "one", f"take {state} 0")
            on(nought, "one", f"take {state} 1")
            for nth in range(2):
                labels[f"take {state} {nth}"] = len(code)
                emit("-2", place)
                emit("zero", "zero", f"s{to[nth]}")
            continue
        emit("zero", "zero", f"s{to[0]}")
    data = {"digit 0": 48, "digit 1": 49, "zero": 0, "one": 1, "two": 2}
    data |= {"-1": -1, "-2": -2, "place 0": 0, "place 1": 0}
    # Each instruction may have a cell for its jump.
    end = 3 * len(code) + len(data) + len(code)
    data |= {"place 0": -end, "place 1": -end - 1}
    names = {name: 3 * len(code) + nth for nth, name in enumerate(data)}
    # Which of the three cells of an instruction is changed.
    changed = order(0, 1, 2).index(1)
    names |= {
        f"into {name}": 3 * here + changed
        for name, here in labels.items()
        if name[0] != "s"
    }
    cells: list[int] = []
    jumps: list[int] = []
    for here, (take, off, to_, prints) in enumerate(code):
        jump = 3 * here + 3 if not to_ else 3 * labels.get(to_, 0)
        if to_ == f"s{len(machine)}":
            jump = -1
        jumps.append(jump)
        if held:
            jump = 3 * len(code) + len(data) + here
        source, target = (names[x] if isinstance(x, str) else x for x in (take, off))
        cells += (*write(source), jump) if prints else order(source, target, jump)
    return " ".join(map(str, [*cells, *data.values(), *jumps]))
