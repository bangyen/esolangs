"""The simplest ZTOALC L generator: a cell a row, on the slotted walk."""

from esolangs.languages.ztoalc_l import walk


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    commands = [
        f"t = [{len(table)}]",
        *(f"t[{row}] = {48 + int(bit)}" for row, bit in enumerate(table)),
        "v = [50]",
        "v[48] = 0",
        "v[49] = 0",
        *(f"v[input] += {1 << k}" for k in reversed(range(n))),
        "print t[v[49]]",
    ]
    lines = _slotted(len(commands))
    held = iter(commands)
    text = {line: next(held) if steps else "jump if 1" for line, steps in lines}
    body = [text.get(line, "") for line in range(2, max(text) + 1)]
    return "\n".join([str(lines[0][0]), *body]) + "\n"


def _every_input(_table: str, n: int) -> list[int]:
    return list(range(n))


def _codes(table: str, _n: int) -> list[tuple[list[str], list[str]]]:
    return [([str(48 + int(bit)) for bit in table], [])]


def _slotted(commands: int) -> walk.Walk:
    return walk._last(walk._slotted(commands), commands)


ROUTES = {
    "constants": ("_constant", None),
    "ignored inputs": ("essential_inputs", _every_input),
    "shared subtrees": ("_subfunctions", _codes),
    "packed words": ("_packed", None),
    "state walk": ("machine", None),
    "halves in step": ("_in_step", lambda *_: ()),
    "steered lines": ("shortest_walk", _slotted),
}
