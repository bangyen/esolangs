"""The simplest Unary generator, and the shipped one: no other program fits the cap.

Without the program for a constant table, or for one input, there is no longer
one to fall back on, so neither is an optimization.
"""

from esolangs.compressed import CompressedText
from esolangs.languages.unary import COMMANDS
from esolangs.languages.unary.generator import _LIMITS


def plain(table: str) -> CompressedText:
    n = len(table).bit_length() - 1
    if len(set(table)) == 1:
        code = "," * n + "[]" * int(table[0])
    else:
        # The one input that decides the answer, by its place from the first.
        at = next(i for i in range(n) if table[0] != table[1 << n - 1 - i])
        code = "," * (at + 1)
        if at < n - 1:
            code += ">" + "," * (n - 1 - at) + "<"
        code += "+" * int(table[0]) + "[++]"
    count = 1
    for command in code:
        count = 8 * count + COMMANDS.index(command)
    return CompressedText.repeated("0", count, limits=_LIMITS)


ROUTES: dict[str, tuple[str, object]] = {}
