"""Bitdeque lookup: a tree over most inputs, into one run of pushes.

The run pushes every word of eight rows somewhere (:func:`_run`).  The
first three inputs become a run of flags, one of them raised.  Each leaf of the
tree over the next inputs tests the flags in turn, a jump a flag, to the place
in the run where its word starts, and the last inputs drop the bits before the
answer.
"""

from collections.abc import Callable

from esolangs.generation.template import InputSlot, TemplateToken

#: Inputs that pick a flag, and inputs that a word holds.
_FLAGS, _WORD = 3, 3


def _run(size: int) -> str:
    """Return a de Bruijn sequence of order ``size``, its start repeated.

    Every string of ``size`` bits stands in it once: a one is put wherever the
    string it ends is new.
    """
    run = "0" * size
    seen = {run}
    while len(seen) < 1 << size:
        bit = "0" if run[1 - size :] + "1" in seen else "1"
        run += bit
        seen.add(run[-size:])
    return run


def bank(table: str, setter: InputSlot) -> list[TemplateToken] | None:
    """Return the bank of a table read in load order, or None below seven inputs."""
    n = len(table).bit_length() - 1
    height = n - _FLAGS - _WORD
    if height < 1:
        return None
    size = 1 << _WORD
    out: list[TemplateToken] = []
    marks: dict[str, int] = {}

    def mark(name: str) -> None:
        # Commands count from 1, and each slot of the load is two.
        marks[name] = 1 + len(out) + n * ("load" in marks)

    def tree(name: str, bits: int, leaf: Callable[[int], list[str]], at: int) -> None:
        """Eject ``bits`` more inputs, then write the leaf they pick."""
        if not bits:
            out.extend(leaf(at))
            return
        out.extend(["EJECT", f"GOTO @{name}{bits}_{2 * at + 1}"])
        tree(name, bits - 1, leaf, 2 * at)
        mark(f"{name}{bits}_{2 * at + 1}")
        tree(name, bits - 1, leaf, 2 * at + 1)

    def raised(rank: int) -> list[str]:
        """Push the raised flag under ``rank`` others."""
        lead = ["PUSH"] if rank % 2 else ["INVERT", "PUSH"]
        flags = ["INVERT", *["PUSH"] * rank, "INVERT"] if rank else []
        return [*lead, *flags, "GOTO @prefix"]

    def tested(group: int) -> list[str]:
        """Drop a flag, and jump if it is raised."""
        code = []
        for at in range(group * size, len(table), size << height):
            word = table[at : at + size]
            # The jump leaves a 1 in the register, which each change flips.
            changes = (str(int(a != b)) for a, b in zip("1" + word, word, strict=False))
            code += ["POP", f"GOTO @{''.join(changes)}"]
        return code

    def dropped(row: int) -> list[str]:
        return ["INVERT"] * (1 - row % 2) + [f"GOTO @drop{row}"]

    out += ["INVERT", "GOTO @load"]
    run = _run(size)
    for at, change in enumerate(run):
        mark(run[at : at + size])
        out += ["INVERT", "PUSH"] if change == "1" else ["PUSH"]
    tree("row", _WORD, dropped, 0)
    for row in reversed(range(size)):
        mark(f"drop{row}")
        out.append("EJECT")
    out.append("GOTO @one")
    for name, answer in (("zero", ["PUSH", "INVERT"]), ("one", ["INVERT", "PUSH"])):
        # No more than size + 1 zeros stand together in what the run pushed.
        mark(name)
        out += ["EJECT", f"GOTO @{name}"] * (size + 2) + [*answer, "GOTO @end"]
    mark("load")
    out += ["INVERT", *[setter] * n]
    tree("flag", _FLAGS, raised, 0)
    mark("prefix")
    tree("group", height, tested, 0)
    mark("end")
    return [
        f"GOTO {marks[token[6:]]}"
        if isinstance(token, str) and token.startswith("GOTO @")
        else token
        for token in out
    ]
