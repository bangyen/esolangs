"""Model Vines from https://esolangs.org/wiki/Vines (203360).

After a blind reader's copy: it was written from the page alone and compiles
the drawing to one operation list, since growth never depends on a value; the
readings the interpreter's Decisions settle are built in.
"""

import random

from esolangs.exceptions import HaltError
from esolangs.runtime.io import ScriptedIO

GENERATIONS = 40
_HEX = "0123456789ABCDEF"
_KEEPS = "oO*@"  # these follow the vine's slant; buds and | do not


def _enter(char, left, came):
    """Return (column offset, exit offset, side, way) for each character entered."""
    entered = []
    if left == "^":
        entered.append((-1, -1, "right", "|"))
    elif (left == "\\" and came != "/") or (left in _KEEPS and came == "\\"):
        entered.append((-1, -1, "", "\\"))
    if char == "^":
        entered.append((0, 0, "left", "|"))
    elif char == "/" and came != "\\":
        entered.append((0, 1, "", "/"))
    elif char == "|" or (char in "bdq" and came == "|"):
        entered.append((0, 0, "", "|"))
    elif char in _KEEPS and came != "\\":
        entered.append((0, int(came == "/"), "", came))
    return entered


def _compile(source):
    """Return the seed values, the operations and the memory size in cells."""
    lines = source.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines or set(lines[-1]) - set(_HEX + " "):
        raise ValueError
    *rows, ground = lines
    width = max(map(len, lines)) + 2
    rows = [row.ljust(width) for row in rows]
    stems = rows[-1] if rows else " " * width
    vines = [
        (c, i, "|") for i, c in enumerate(c for c, g in enumerate(ground) if g != " ")
    ]
    seeds = [int(g, 16) for g in ground if g != " "]
    digits = "".join(_HEX[seeds[i]] for c, i, _ in vines if c and stems[c - 1] == "\\")
    pressed = [i for c, i, _ in vines if stems[c] == "/"]
    if len(pressed) % 2:
        raise ValueError
    for i in pressed:
        seeds[i] = 0  # no key is held
    ops, count = [], len(seeds)
    for row in reversed(rows):
        acts, leaving = [], {}
        for x, vine, came in vines:
            left = row[x - 1] if x else " "
            if {row[x], left} & set("┐└│┌┘"):
                raise ValueError  # a path character the page does not implement
            for k, (column, out, side, way) in enumerate(_enter(row[x], left, came)):
                name = vine
                if k:
                    name, count = count, count + 1
                    ops.append(("copy", name, vine))
                acts.append((x + column, name))
                leaving.setdefault(x + out, []).append((x + column, side, name, way))
        for column, name in acts:
            ops.append((row[column], name, None))
            leaves = (column > 0 and row[column - 1] == "<", row[column + 1] == ">")
            if all(leaves):
                raise ValueError
            ops.extend(
                (leaf, name, None) for leaf, on in zip("<>", leaves, strict=True) if on
            )
        vines = []
        for x, group in sorted(leaving.items()):
            hats = {side: name for _, side, name, _ in group if side}
            if len(hats) == 1:
                raise ValueError
            if hats:
                ops.append(("nudge", hats["left"], hats["right"]))
            # Stable: vines sharing a character stay left to right.
            joined = sorted(
                (entry for entry in group if entry[1] != "right"),
                key=lambda entry: entry[0],
            )
            first, alone = joined[0][2], len(joined) == 1
            if not alone:
                ops.append(("nor", first, [entry[2] for entry in joined[1:]]))
            vines.append((x, first, joined[0][3] if alone else "|"))
    return seeds, ops, count, 2 * int(digits or "0", 16)


def _grow(seeds, ops, count, plane):
    value, pointer = [*seeds, *[0] * (count - len(seeds))], [0] * count
    for op, vine, other in ops:
        if op in "oO":
            value[vine] = 15 - value[vine]
        elif op == "<":
            value[vine] = value[vine] * 2 % 16
        elif op == ">":
            value[vine] //= 2
        elif op == "copy":
            value[vine], pointer[vine] = value[other], pointer[other]
        elif op == "nor":
            for each in other:
                value[vine] |= value[each]
            value[vine] = 15 - value[vine]
        elif op == "*":
            value[vine] = plane[pointer[vine]] if plane else 15
        elif op == "@" and plane:
            plane[pointer[vine]] = value[vine]
        elif op == "nudge" and plane:
            pointer[vine] = (pointer[vine] * 16 + value[other]) % len(plane)
        elif op in "bdq" and plane:
            moved = {"b": pointer[vine] + 1, "d": pointer[vine] - 1, "q": 0}[op]
            pointer[vine] = moved % len(plane)


def predict(source):
    """Return the plane after each generation and what the halt prints, if any."""
    try:
        seeds, ops, count, cells = _compile(source)
    except ValueError:
        return "syntax", None
    plane, planes = [0] * cells, []
    while len(planes) < GENERATIONS:
        before = list(plane)
        _grow(seeds, ops, count, plane)
        planes.append("".join(_HEX[cell] for cell in plane))
        if plane == before:
            return planes, " ".join(["Memory:", *planes[-1]])
    return planes, ""


def check(factory, source):
    """Compare the memory plane after every generation, and the halt's output."""
    io = ScriptedIO("")
    planes = []
    try:
        machine = factory(source, io)
        for _ in range(GENERATIONS * (source.count("\n") + 2)):
            if machine.halted or len(planes) == GENERATIONS:
                break
            generation = machine.generation
            machine.step()
            if machine.halted or machine.generation != generation:
                planes.append("".join(_HEX[cell] for cell in machine.memory))
        actual = planes, io.getvalue()
    except (HaltError, EOFError):
        raise AssertionError(source) from None
    except ValueError:
        actual = "syntax", None
    expected = predict(source)
    assert actual == expected, source
    return expected


def gardens(seed, count, examples):
    """Yield vines grown upward at random, and examples with characters changed."""
    rng = random.Random(seed)
    for _ in range(count):
        if rng.random() < 0.3:
            cells = list(rng.choice(examples))
            for _ in range(rng.randint(0, 2)):
                at = rng.randrange(len(cells))
                if cells[at] != "\n":
                    cells[at] = rng.choice("|/\\oO*@bdq<>^  " + _HEX)
            yield "".join(cells)
            continue
        yield _sow(rng)


def _sow(rng):
    width = rng.randint(4, 18)
    ground, row = [" "] * (width + 12), [" "] * (width + 12)
    live = {}
    for x in rng.sample(range(1, width), min(width - 1, rng.randint(1, 5))):
        ground[x] = rng.choice(_HEX)
        char = rng.choice("||||\\\\")
        row[x - (char == "\\")] = char
        live[x - (char == "\\")] = -(char == "\\")
    rows = [ground, row]
    for _ in range(rng.randint(1, 9)):
        row, grown = [" "] * (width + 12), {}
        for x, slant in sorted(live.items()):
            for _ in range(1 + (rng.random() < 0.12)):
                char = rng.choice("||/\\oOo*@@@bdq^" if rng.random() < 0.95 else " ")
                step = {"/": 1, "\\": -1}.get(char, slant if char in _KEEPS else 0)
                column = x - (step < 0)
                if char != " " and column >= 0 and row[column] == " ":
                    row[column] = char
                    grown[max(0, x + step)] = step
        for column, char in enumerate(row):
            if char == " " and rng.random() < 0.05:
                row[column] = rng.choice("<>")
        rows.append(row)
        live = grown
    return "\n".join("".join(row).rstrip() for row in reversed(rows))
