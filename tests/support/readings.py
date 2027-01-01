"""Run generated programs under both readings of an input the page leaves open.

``docs/limitations.md``: a first implementation's answers may not depend on a
reading the page leaves open, tested by flipping it and running every row
through n = 3 plus sampled larger tables.  The flip here reads the characters
"0" and "1" as the digits' values, 0 and 1, instead of their codes.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import pytest

from esolangs.runtime.io import IO, ScriptedIO

READINGS = ("code", "digit")


@contextmanager
def reading(which: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Within the block, ``"digit"`` makes a read of "0" or "1" give 0 or 1."""
    if which == "digit":
        code = IO.input_char

        def digit(io: IO, prompt: str = "Input: ") -> int:
            value = code(io, prompt)
            return value - 48 if value in (48, 49) else value

        with monkeypatch.context() as patch:
            patch.setattr(IO, "input_char", digit)
            yield
    else:
        yield


def read_value(which: str, monkeypatch: pytest.MonkeyPatch) -> int:
    """The positive control: what a read of "1" gives under ``which``."""
    with reading(which, monkeypatch):
        return ScriptedIO("1").input_char()


def tables(larger: dict[int, int], seed: int = 1847) -> list[str]:
    """Every table through n = 3, then ``larger[n]`` random tables at each n."""
    found = [format(v, f"0{1 << n}b") for n in (1, 2, 3) for v in range(1 << (1 << n))]
    rng = random.Random(seed)
    for n, count in larger.items():
        found += [f"{rng.getrandbits(1 << n):0{1 << n}b}" for _ in range(count)]
    return found


def wrong_rows(
    source: str,
    table: str,
    run: Callable[[str, IO], None],
    rows: int | None = None,
    seed: int = 0,
) -> list[int]:
    """Rows whose run fails, prints another answer or leaves input unread."""
    n = len(table).bit_length() - 1
    picked = range(1 << n)
    if rows is not None and rows < 1 << n:
        picked = sorted(random.Random(seed).sample(picked, rows))
    wrong = []
    for row in picked:
        io = ScriptedIO(f"{row:0{n}b}")
        try:
            run(source, io)
        except Exception:
            wrong.append(row)
            continue
        if io.getvalue() != table[row] or io.reads != n:
            wrong.append(row)
    return wrong
