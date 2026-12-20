"""Cyclic tag systems in Monotonic Boolfuck: docs/proofs/efficiency.md."""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.monotonic_boolfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.cyclic_words import check_cyclic, simulate


def compile_cyclic(productions: Sequence[str], word: str) -> str:
    """Return the program for a cyclic tag system, which prints each bit it reads.

    A bit of the word has six cells: whether it is there, whether it is a 1, whether it
    is a 0, whether it is read, and two that stay 0.
    """
    right, left = ">" * 6, "<" * 6

    def add(bits: str) -> str:
        return "".join("1" + (">1<" if bit == "1" else ">>1<<") + right for bit in bits)

    # Past the last bit, then to the first that is not read, and one back.
    home = f"{left}[{left}]{right}>>>[{right}]{'<' * 5}"
    out = [right, add(word), left * len(word), "["]
    for production in productions:
        one = f"[;>>1<<<[{right}]{add(production)}{home}]"
        # Both ways lead to the last cell.
        nought = "[>>;<1>>]"
        # With no bit left, this moves over empty cells, and all the others too.
        out.append(f"[>{one}>{nought}]>")
    return "".join([*out, "]"])


def _bits(text: str) -> str:
    return "".join(f"{ord(char):08b}"[::-1] for char in text)


def test_cyclic_tag_systems_run() -> None:
    def read(productions: Sequence[str], word: str) -> str:
        bits = _bits(native_runner(run)(compile_cyclic(productions, word)))
        # The last byte is filled up with 0s, and the last bit read may be one.
        simulated = simulate(productions, word, 300)
        assert simulated is not None
        assert len(bits) == -(-len(simulated) // 8) * 8
        assert "1" not in bits[len(simulated) :]
        return bits[: len(simulated)]

    check_cyclic(read)
