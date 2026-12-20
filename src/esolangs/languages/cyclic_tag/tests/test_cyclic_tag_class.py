"""Cyclic tag systems in Cyclic tag: docs/proofs/efficiency.md."""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.cyclic_tag.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.cyclic_words import check_cyclic


def _read(productions: Sequence[str], word: str) -> str:
    """Return the bits that are deleted."""
    machine = _Machine(f"{';'.join(productions)},{word}", ScriptedIO())
    bits = ""
    while not machine.halted:
        bits += machine.data[0]
        machine.step()
    return bits


def test_cyclic_tag_systems_run() -> None:
    check_cyclic(_read)
