"""Bitdeque lookup with words of ten rows: :mod:`.bank`, its row number divided by ten.

Ten rows a word need ``2 ** 10`` places to land on, which the run has from n=14,
and a fifth fewer jumps than eight rows.  The first seven inputs leave a count of
zeros at the head; a loop of ten pops takes them, and each ten puts zeros at the
tail, so the run starts that many words further on.  Where the head's 1 stops the
loop, the pops past the last ten are the row in the word, two ones each.
"""

from esolangs.generation.projection import read_at
from esolangs.generation.template import InputSlot, TemplateToken
from esolangs.languages.bitdeque.bank import (
    _ENTRY,
    _Code,
    _end_at_last_invert,
    _halve,
    _zeros,
)

#: Rows a word, and the inputs counted and divided by them.
_ROWS, _COUNTED = 10, 7
#: The tens a count of the counted inputs holds.
_TENS = ((1 << _COUNTED) - 1) // _ROWS + 1


def divided(
    table: str, kept: list[int], setter: InputSlot
) -> list[TemplateToken] | None:
    """Return the bank of ten rows a jump, or None where inputs are too few.

    ``kept`` are the inputs the table is read at: seven are divided, some more count
    the zeros, and a tree over the rest picks where the run starts.
    """
    n, picks = len(table).bit_length() - 1, len(kept) - _COUNTED
    # The tree's leaves need a pop before them, so it needs an input.
    if picks < 3:
        return None
    low = picks // 2 + 1
    roles = _roles(kept, n, low)
    high = picks - low
    block = _TENS << low
    jumps = block << high
    spare = max((1 << _ROWS) - jumps, 0)
    doublings = max(_ROWS, (jumps + spare).bit_length())
    code = _Code(setter)
    code.add("INVERT >load")
    code.out += [""] * (2 * jumps) + ["POP"] * spare
    _halve(code)
    code.mark(">load")
    _zeros(code, doublings)
    # A 1 at each end: the head's stops the loop, the tail's ends the count.
    code.add("INVERT INJECT PUSH")
    _load(code, roles)
    _tree(code, high, 0, block)
    _end_at_last_invert(code)

    rows = read_at(table, kept, n)
    words = [0] * jumps
    for row, (jump, place) in enumerate(_places(roles, low)):
        words[jump] |= (rows[row] == "1") << place
    ends: dict[int, int] = {}
    for at in range(jumps + spare):
        left = (1 << doublings) + 1 - (jumps + spare - at)
        ends.setdefault(left % (1 << _ROWS), _ENTRY + min(at, jumps) + at)
    for jump, value in enumerate(words):
        at = _ENTRY - 1 + 2 * jump
        code.out[at : at + 2] = ["POP", f"GOTO {ends[value]}"]
    return code.placed()


def _roles(kept: list[int], n: int, low: int) -> list[str]:
    """Return each input's role: ignored, counted, low or tree, in kept order."""
    roles = ["ignored"] * n
    for done, position in enumerate(sorted(kept)):
        roles[position] = (
            "counted" if done < _COUNTED else "low" if done < _COUNTED + low else "tree"
        )
    return roles


def _load(code: _Code, roles: list[str]) -> None:
    """Push and pop each input, then divide after the last counted one.

    A counted input popped as 0 puts zeros at the head, a low one at the tail; a
    tree input stays for the tree.
    """
    counted = roles.count("counted")
    bit = 0
    for position, role in enumerate(roles):
        code.out.append(code.setter)
        code.slots += 1
        here = f">at{position}"
        if role == "ignored":
            # The register is 1 after either bit.
            code.add(f"POP {here} INVERT")
        elif role == "counted":
            counted -= 1
            code.add(f"POP {here}" + " INJECT" * (1 << counted))
        elif role == "low":
            code.add(f"POP {here}" + " PUSH" * (1 << bit))
            bit += 1
        if role != "tree":
            code.mark(here)
        if role == "counted" and not counted:
            _divide(code, roles.count("low"))


def _divide(code: _Code, low: int) -> None:
    """Pop the head's zeros in tens, ``2 ** low`` zeros at the tail a ten.

    The head's 1 ends it; a chain of ones puts two back for each pop past the last
    ten, then the 1.
    """
    code.mark(">ten")
    code.add(" ".join(f"EJECT >row{place}" for place in range(_ROWS)))
    code.add("PUSH " * (1 << low) + "INVERT >ten")
    for place in reversed(range(_ROWS)):
        code.mark(f">row{place}")
        code.add("INJECT INJECT" if place else "INJECT")


def _tree(code: _Code, height: int, at: int, block: int) -> None:
    """Pop the last ``height`` inputs and jump into the run ``block`` jumps apart."""
    if not height:
        code.out += ["INVERT", f"GOTO {_ENTRY + 2 * block * at}"]
        return
    code.out.append("POP")
    if height == 1:
        code.out.append(f"GOTO {_ENTRY + 2 * block * (at + 1)}")
        _tree(code, 0, at, block)
        return
    one = f">tree{height}_{at}"
    code.add(one)
    _tree(code, height - 1, at, block)
    code.mark(one)
    _tree(code, height - 1, at + (1 << height - 1), block)


def _places(roles: list[str], low: int) -> list[tuple[int, int]]:
    """Return the jump and the row in its word for every row of the kept inputs.

    A row is its kept inputs, the first most significant.  An input's setter pushes
    it inverted where the register is 1, and flips the register; a pop then sets
    the register to the bit.
    """
    width = len(roles) - roles.count("ignored")
    out: list[tuple[int, int]] = []
    for row in range(1 << width):
        register, seen, count, zeros, tree = 1, 0, 0, 0, 0
        counted, low_bit, tree_bit = roles.count("counted"), 0, 0
        for role in roles:
            if role == "ignored":
                register = 1
                continue
            seen += 1
            before = register
            pushed = (row >> width - seen & 1) ^ before
            register = pushed
            if role == "counted":
                counted -= 1
                count += (not pushed) << counted
                if not counted:
                    # The chain of ones ends the division with the register 1.
                    register = 1
            elif role == "low":
                zeros += (not pushed) << low_bit
                low_bit += 1
            else:
                # The last pushed is the first popped, the higher half.
                tree |= pushed << tree_bit
                tree_bit += 1
                register = before ^ 1
        out.append((((tree * _TENS + count // _ROWS) << low) + zeros, count % _ROWS))
    return out
