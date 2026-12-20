"""Two-counter machines in Monotonic Boolfuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from esolangs.languages.monotonic_boolfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.cyclic_words import check_cyclic, simulate

#: A record's columns: live, never set, then each counter's ups and downs.
_LIVE, _ZERO, _UP, _DOWN, _STATE = 0, 1, (2, 4), (3, 5), 6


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


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program; a step writes one new record, and no bit is cleared."""
    shift = sum(start)
    states: list[tuple[str, int, list[int]]] = [
        ("inc", int(i >= start[0]), [i + 1]) for i in range(shift)
    ]
    for op, arg, *targets in machine:
        states.append((op, arg, [target + shift for target in targets]))
    width = _STATE + len(states)

    def go(source: int, target: int, records: int = 0) -> str:
        cells = target - source + records * width
        return (">" if cells > 0 else "<") * abs(cells)

    right, left = f"[{'>' * width}]", f"[{'<' * width}]"

    def enter(state: int) -> str:
        """From the new record's live cell, name its state; a halt leaves it dead."""
        if state == len(states):
            return ""
        return "1" + go(_LIVE, _STATE + state) + "1" + go(_STATE + state, _LIVE)

    def first_zero(column: int) -> str:
        """From a live cell, go to the first record whose ``column`` is 0."""
        return left + go(_LIVE, column, 1) + right

    # The record before the first stays 0 and is where a leftward walk ends.
    out = [">" * width + "1" + go(_LIVE, _STATE) + "1" + go(_STATE, _LIVE) + "["]
    at = _LIVE
    for state, (op, arg, to) in enumerate(states):
        here = _STATE + state
        out.append(go(at, here) + "[" + go(here, _LIVE))
        if op == "inc":
            up = _UP[arg]
            out.append(first_zero(up) + "1" + go(up, _LIVE) + right + enter(to[0]))
            out.append(go(_LIVE, here, 1))
        elif op == "out":
            bits = f"{48 + arg:08b}"[::-1]
            for bit in bits:
                cell = _LIVE if bit == "1" else _ZERO
                out.append(go(_LIVE, cell) + ";" + go(cell, _LIVE))
            out.append(right + enter(to[0]) + go(_LIVE, here, 1))
        else:
            up, down = _UP[arg], _DOWN[arg]
            out.append(first_zero(down) + go(down, up))
            # Positive: more ups than downs.  Ends one record past the new one.
            out.append("[" + go(up, down) + "1" + go(down, _LIVE) + right)
            out.append(enter(to[0]) + go(_LIVE, up, 1) + "]" + go(up, _LIVE))
            # Zero: still on a live record, so this runs instead.
            out.append("[" + right + enter(to[1]) + go(_LIVE, _LIVE, 1) + "]")
            out.append(go(_LIVE, here))
        out.append("]")
        at = here
    out.append(go(at, _LIVE, -1) + "]")
    return "".join(out)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run), count=60)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Monotonic Boolfuck", compile_machine)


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
