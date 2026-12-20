"""Cyclic tag systems in artppeice: docs/proofs/efficiency.md."""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.artppeice.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.cyclic_words import check_cyclic


def _read(productions: Sequence[str], word: str) -> str:
    """Return the bits that leave queue ``1``; queue ``0`` takes what a 0 drops."""
    lines = [f"-!- 1 has joined. ({' '.join(word)})", "-!- 0 has joined. ()"]
    lines += [f"<1> {' '.join(production)}" for production in productions]
    code = "\n".join(f"00:00:00 {line}" for line in lines)
    machine = _Machine(code, ScriptedIO())
    bits = ""
    while not machine.halted:
        words = list(machine.queues["1"]) if "1" in machine.queues else []
        turn = machine.ind >= 2
        machine.step()
        bits += words[0] if turn and words else ""
    return bits


def test_cyclic_tag_systems_run() -> None:
    check_cyclic(_read)
