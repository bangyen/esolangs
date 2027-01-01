"""Shared test helpers for the OISC (one-instruction) interpreters."""

import pytest

from esolangs.runtime.io import ScriptedIO


def memory(instructions, cells=None):
    """Build the initial-memory code string."""
    mem = []
    for ins in instructions:
        mem.extend(ins)
    cells = cells or {}
    while len(mem) <= max(cells, default=-1):
        mem.append(0)
    for addr, value in cells.items():
        mem[addr] = value
    return " ".join(map(str, mem))


def run_program(run, code, stdin="", *, eof_halts=False):
    """Run ``code`` through ``run`` (the interpreter's ``run``) and return output.

    A read past the end of ``stdin`` raises, unless the test says that is
    where its program stops (``eof_halts``): then it must raise there.
    """
    io = ScriptedIO(stdin)
    if not eof_halts:
        run(code, io)
        return io.getvalue()
    with pytest.raises(EOFError):
        run(code, io)
    return io.getvalue()
