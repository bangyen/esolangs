"""Cyclic tag systems in Bitwise Cyclic Tag: docs/proofs/efficiency.md."""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.bitwise_cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.cyclic_words import check_cyclic


def _read(productions: Sequence[str], word: str) -> str:
    """Return the bits that are deleted by a program of ``1x`` for a bit, then ``0``."""
    program = "".join(
        "".join("1" + bit for bit in production) + "0" for production in productions
    )
    machine = _Machine(f"{program},{word}", ScriptedIO())
    bits = ""
    while not machine.halted:
        read, bit = machine.read, machine.data[0]
        machine.step()
        bits += bit if machine.read != read else ""
    return bits


def test_cyclic_tag_systems_run() -> None:
    check_cyclic(_read)
