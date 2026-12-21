"""Replay the seven-input character maximum. The census takes about 17 CPU-minutes."""

import subprocess
import tempfile
from math import comb
from pathlib import Path

from esolangs.languages.collatz_multiverse._constants import _cm_constants, _cm_plan
from esolangs.languages.collatz_multiverse.generator import (
    _CM_PAD,
    _cm_cells,
    collatz_multiverse,
)

from .cell_bounds import _few_cells


def _parameters(n: int = 7) -> str:
    base = [
        _few_cells(n, count, invert=invert)
        for count in (15, 16)
        for invert in (False, True)
    ]
    rows = [" ".join(map(str, base))]
    for value in range(3, 61):
        factor, addend = _cm_plan(value)
        build = sum(len(line) + 1 for line in _cm_constants({value}, pending={value}))
        capture = len(f"k{value}=z x+lineNumber,NOT PRINT.") - len(_CM_PAD)
        if value % 4 == 0:
            assert build - capture >= 33
        rows.append(f"{value} {factor} {addend} {build} {capture}")
    return "\n".join(rows)


def _small_routes(n: int = 7, maximum: int = 4126) -> None:
    for count in range(1, 15):
        total = sum(_few_cells(n, count, invert=p) for p in (False, True))
        # Line 4+4j holds bit zero of code j. Each even mask leaves a
        # directly needed weight on that line, except at the final code.
        # Across polarities at least count-2 such captures save 33 chars each.
        if count >= 12:
            total -= 33 * (count - 2)
        if n >= 9 and count >= 13:
            # Opposite polarities reserve distinct top masks. Their code-zero
            # frequencies sum to at least the two largest frequencies.
            slots = 1 << (n - 2)
            total -= 14 * ((2 * slots + count - 1) // count - 2) + 4
        assert total // 2 < maximum
    for mask in range(1 << n):
        for bias in (0, 1):
            table = "".join(
                str(((row & mask).bit_count() ^ bias) & 1) for row in range(1 << n)
            )
            assert len(collatz_multiverse(table)) < maximum
    for bit in ("0", "1"):
        other = str(1 - int(bit))
        for table in (bit + other * ((1 << n) - 1), other * ((1 << n) - 1) + bit):
            assert len(collatz_multiverse(table)) < maximum


def verify() -> None:
    """Count every all-essential histogram and check the largest emitted source."""
    _small_routes()
    # A projected nonaffine lookup adds one ordinary input-read line to a
    # six-input lookup. All register indices still occupy one digit.
    assert 3412 + len("w6=z x+input,NOT PRINT.\n") < 4126
    for array, data, delta in (("D", "k1", 13), ("A", "k60", 14)):
        lines: list[str] = []
        _cm_cells(lines, array, [data, None], "s")
        assert len(lines[-2]) - len(lines[-1]) == delta
    params = _parameters()
    source = Path(__file__).with_name("seven_census.cpp")
    with tempfile.TemporaryDirectory() as tmp:
        exe = str(Path(tmp) / "census")
        subprocess.run(["c++", "-O3", "-std=c++17", str(source), "-o", exe], check=True)
        for omitted in range(-1, 16):
            run = subprocess.run(
                [exe, str(omitted)],
                input=params,
                text=True,
                capture_output=True,
                check=True,
            )
            count, maximum, *frequency = map(int, run.stdout.split())
            assert count == comb(31, 15 if omitted == -1 else 14)
            assert sum(frequency) == 32
            assert maximum <= 4126
            if omitted == -1:
                assert maximum == 4126


if __name__ == "__main__":
    verify()
