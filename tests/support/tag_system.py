"""Two-counter machines as 6-tag systems, and those as cyclic tag systems.

A step takes the first six symbols off the word and appends the production of the
first.  Between states the word is ``N = 2^a 3^b`` units and a head, all tagged
with the state.  A unit has six symbols in a state that multiplies, so each is
read once.  In a state that tests ``N`` for 2 or 3 it has nine or eight: the
reader's offset at the head then tells the remainder, and reads every unit at
exactly one of the places that count it.
"""

from __future__ import annotations

from collections.abc import Sequence

from tests.support.counter_machine import Machine

type Word = list[str]
type Productions = dict[str, Word]

PAD = "."
#: The symbol that stands for a unit of ``N`` once the machine has halted.
LEFT = "left"


def _block(*at: tuple[int, str], size: int = 6) -> Word:
    """Return ``size`` symbols, all of them blank but those given."""
    word = [PAD] * size
    for place, symbol in at:
        word[place] = symbol
    return word


def lower(machine: Machine, start: Sequence[int]) -> tuple[Productions, Word]:
    """Return the productions and the first word; the word dies out at the halt."""
    halt = len(machine)
    rules: Productions = {PAD: [], LEFT: []}

    def unit(state: int) -> Word:
        """Return what stands for 1 in ``N``."""
        if state == halt:
            return _block((0, LEFT))
        op, arg, *_ = machine[state]
        name = f"n{state}"
        if op == "inc":
            return _block((0, name))
        if arg == 0:
            # Even units are read at 0 and 6, odd ones at 3.
            return _block((0, name), (3, name), size=9)
        return _block((0, name), (2, name), (4, name), size=8)

    def head(state: int) -> Word:
        if state == halt:
            return []
        op, _, *_ = machine[state]
        if op == "inc":
            return _block((0, f"head{state}"))
        return _block(
            (0, f"head{state}"), *((at, f"none{state}.{at}") for at in (2, 3, 4))
        )

    for state, (op, arg, *to) in enumerate(machine):
        prime, name, top = 2 + arg, f"n{state}", f"head{state}"
        if op == "inc":
            rules[name] = unit(to[0]) * prime
            rules[top] = head(to[0])
            continue
        # The offset that the head was read at lasts through the next units, so
        # they know the remainder too.
        rules[name] = _block(
            (0, f"share{state}"), *((at, f"keep{state}") for at in (2, 3, 4))
        )
        rules[top] = _block((0, f"shared{state}"))
        rules[f"keep{state}"] = unit(to[1])
        for at in (2, 3, 4):
            rules[f"none{state}.{at}"] = _block((at, f"kept{state}"), size=6 + at)
        rules[f"kept{state}"] = head(to[1])
        # ``N`` units of six over the prime make six to a unit of the quotient.
        rules[f"share{state}"] = [f"part{state}"] * (6 // prime)
        rules[f"shared{state}"] = _block((0, f"parted{state}"))
        rules[f"part{state}"] = unit(to[0])
        rules[f"parted{state}"] = head(to[0])
    count = 2 ** start[0] * 3 ** start[1]
    return rules, unit(0) * count + head(0)


def cyclic(rules: Productions, word: Word) -> tuple[list[str], str, int]:
    """Return the productions, queue and bits a symbol of a cyclic tag system.

    Bit ``i`` of a symbol is 1 for symbol number ``i``; ``LEFT`` is number 0.
    Only the first of every six symbols has productions.
    """
    names = sorted(rules, key=lambda name: name != LEFT)
    size = len(names)
    codes = {name: "0" * i + "1" + "0" * (size - 1 - i) for i, name in enumerate(names)}

    def bits(symbols: Word) -> str:
        return "".join(codes[symbol] for symbol in symbols)

    productions = [bits(rules[name]) for name in names]
    return productions + [""] * (5 * size), bits(word), size


def shown(count: int) -> str:
    """Return the counters in ``count`` units as the simulator prints them."""
    parts = []
    for prime in (2, 3):
        power = 0
        while count % prime == 0:
            count, power = count // prime, power + 1
        parts.append("1" * power)
    return "0".join(parts)
