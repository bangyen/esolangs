"""A blind cheeseburger model: written 2026-12-23 from the page text alone."""

from __future__ import annotations

import re

#: ``(n, None)`` adds to cell n; ``(a, b)`` copies.
type _Instruction = tuple[int, int | None]
_INC = re.compile(r"\+([0-9]+)")
_MOV = re.compile(r"~[ \t]*(-?[0-9]+)[ \t]+(-?[0-9]+)")


def _parse(source: str) -> list[_Instruction] | None:
    program: list[_Instruction] = []
    for raw in source.split("\n"):
        line = raw.strip()
        if not line:
            continue
        if m := _INC.fullmatch(line):
            program.append((int(m[1]), None))
        elif m := _MOV.fullmatch(line):
            program.append((int(m[1]), int(m[2])))
        else:
            return None
    return program


def run(source: str, stdin: str, cap: int) -> tuple[str, str]:
    """Return (status, output)."""
    program = _parse(source)
    if program is None:
        return "err", ""
    if not program:
        # The page leaves this open; the brief chose it, as for our interpreter.
        return "ok", ""
    mem: dict[int, int] = {}
    out: list[str] = []
    pos = 0
    for step in range(cap):
        a, b = program[step % len(program)]
        if b is None:  # +n: direct address
            mem[a] = mem.get(a, 0) + 1
        elif a < 0 and b < 0:
            return "ok", "".join(out)
        elif a < 0:
            if pos >= len(stdin):
                return "eof", "".join(out)
            target = mem.get(b, 0)
            mem[target] = ord(stdin[pos])
            pos += 1
        else:
            source_addr = mem.get(a, 0)
            value = mem.get(source_addr, 0)
            if b < 0:
                out.append(chr(value % 256))
            else:
                mem[mem.get(b, 0)] = value
    return "cap", "".join(out)
