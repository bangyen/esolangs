r"""The one line-ending rule for line-structured source (docs/limitations.md).

LF, CRLF and a lone CR each end a line, and nothing else does: a form feed,
a vertical tab, NEL or U+2028 is an ordinary character of its line, whatever
``str.splitlines`` says.  One final terminator ends the last line rather
than starting an empty one, so ``a\n`` is one line and ``a\n\n`` is two.
"""

import re

_LINE_END = re.compile(r"[\r\n]")


def normalize_line_endings(text: str) -> str:
    """Return ``text`` with CRLF and lone CR written as LF."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def source_lines(text: str, *, keepends: bool = False) -> list[str]:
    """Split ``text`` into lines by the rule above.

    ``keepends`` keeps each line's terminator, written as LF.
    """
    text = normalize_line_endings(text)
    if not text:
        return []
    lines = text.removesuffix("\n").split("\n")
    if not keepends:
        return lines
    ended = [line + "\n" for line in lines]
    if not text.endswith("\n"):
        ended[-1] = ended[-1].removesuffix("\n")
    return ended


def line_end(text: str, start: int) -> int:
    """Return where the line holding ``text[start]`` ends, or -1 at none.

    The index is that of the line's LF or CR, so a comment "to the end of
    the line" stops at the same place a line split would.
    """
    found = _LINE_END.search(text, start)
    return -1 if found is None else found.start()
