"""Bitdeque lookup: a tree over some inputs, into one run of pushes.

The first inputs become two counts, each a run of pushed zeros of which an input may
skip a part.  Each leaf of the tree over the other inputs tests the second count a
bit at a time, a jump a bit, to a place in the run.  The ones pushed from there on
are eight rows as a number, which the first count halves down to the answer's bit.
"""

from esolangs.generation.template import InputSlot, TemplateToken

#: Inputs that a word holds, and at most how many pick a jump of a leaf.
_WORD, _JUMPS = 3, 5

#: The first push, counted from 1.
_ENTRY = 3


def bank(table: str, setter: InputSlot) -> list[TemplateToken] | None:
    """Return the bank of a table read in load order, or None below five inputs."""
    n = len(table).bit_length() - 1
    jumps = min(_JUMPS, n - _WORD - 1)
    if jumps < 1:
        return None
    height = n - _WORD - jumps
    most = (1 << (1 << _WORD)) - 1
    out: list[TemplateToken] = []
    marks: dict[str, int] = {}

    def mark(name: str) -> None:
        # Commands count from 1, and each slot of the load is two.
        marks[name] = 1 + len(out) + n * ("load" in marks)

    def count(name: str, bits: int, each: int) -> None:
        """Push ``each`` zeros a row of ``bits`` inputs after the one they pick."""
        for bit in reversed(range(bits)):
            out.extend(["EJECT", f"GOTO @{name}{bit}", *["PUSH"] * (each << bit)])
            mark(f"{name}{bit}")

    def tree(bits: int, at: int) -> None:
        """Eject ``bits`` more inputs, then test the count for the words they leave."""
        if bits:
            out.extend(["EJECT", f"GOTO @tree{bits}_{2 * at + 1}"])
            tree(bits - 1, 2 * at)
            mark(f"tree{bits}_{2 * at + 1}")
            tree(bits - 1, 2 * at + 1)
            return
        for pick in reversed(range(1 << jumps)):
            first = pick << height | at
            word = table[first :: 1 << n - _WORD]
            out.extend(["POP", f"GOTO {_ENTRY + (~int(word, 2) & most)}"])

    out += ["INVERT", "GOTO @load"]
    out += ["PUSH"] * (most + 1)
    # A round halves the ones, rounded up, from one end of the deque to the other.  An
    # even number is a 1 of the word.  The round takes a zero at the far end of the
    # ones and one more past it; where that is a one, no round is left.
    for here, there, pop, push in (
        ("back", "front", "POP", "INJECT"),
        ("front", "back", "EJECT", "PUSH"),
    ):
        mark(here)
        out += [pop, f"GOTO @{here}odd", pop, "GOTO @one", "INVERT", f"GOTO @{there}"]
        mark(f"{here}odd")
        out += [push, pop, f"GOTO @{here}", pop, "GOTO @zero"]
        out += ["INVERT", f"GOTO @{there}"]
    for name, answer in (("zero", ["PUSH", "INVERT"]), ("one", ["INVERT", "PUSH"])):
        mark(name)
        out += ["POP", f"GOTO @{name}", *answer, "GOTO @end"]
    mark("load")
    # An odd number of slots leaves a 1, which will end the second count.
    slots = [setter] * n
    out += ["INVERT", *slots[:_WORD], "PUSH", *slots[_WORD:]]
    # One zero more ends the first round; the load leaves its length's parity.
    out += [*["INVERT"] * (n % 2), "PUSH"]
    count("row", _WORD, 2)
    out += ["EJECT", "PUSH"]
    count("jump", jumps, 1)
    tree(height, 0)
    mark("end")
    return [
        f"GOTO {marks[token[6:]]}"
        if isinstance(token, str) and token.startswith("GOTO @")
        else token
        for token in out
    ]
