"""Generated programs under the page's endless rerun, not the repo's stop at EOF.

The interpreter ends a scripted run at the first EOF read (interpreter.py,
Decisions: "The wiki has EOF zero the accumulator and the code rerun; this
also ends the scripted run there"), so it never runs the pass after a record and
cannot see a broken EOF mask.  Here the page's own rules run instead: the code
reruns forever, ``,`` at EOF sets the accumulator to 0 and the run goes on,
``.`` prints the accumulator less one unless it is 0, ``!`` stops at 0.  A
record's pass prints its answer and every later pass must print nothing.  The
mask one read short fails it ([ablations.amplified_mask]).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager

import pytest

from esolangs.generation.projection import input_weights
from esolangs.languages.suffolk import generator, walk

#: Passes run before a start-of-pass state must repeat.
_PASSES = 40


def _page_output(program: str, data: str) -> str | None:
    """Everything printed until a pass starts in a state seen before, or None.

    ``<`` and ``!`` rewind the pointer; ``,`` and ``.`` leave it, as in
    interpreter.py.
    """
    tape: dict[int, int] = {}
    acc = pos = ptr = 0
    out: list[str] = []
    seen = set()
    for _ in range(_PASSES):
        key = (acc, pos, ptr, tuple(sorted((k, v) for k, v in tape.items() if v)))
        if key in seen:
            return "".join(out)
        seen.add(key)
        for op in program:
            if op == ">":
                ptr += 1
            elif op == "<":
                acc += tape.get(ptr, 0)
                ptr = 0
            elif op == "!":
                tape[ptr] = max(0, tape.get(ptr, 0) + 1 - acc)
                acc = ptr = 0
            elif op == ",":
                acc = acc + ord(data[pos]) if pos < len(data) else 0
                pos += pos < len(data)
            elif op == "." and acc:
                out.append(chr(acc - 1))
    return None


#: Tables at n <= 6, each route and an ignored last input among them.
_TABLES = {
    "constant 0": "0000",
    "constant 1": "1" * 64,
    "counted": "10101010",
    "counted, last ignored": "11001100",
    "signed": "1101",
    "signed, last ignored": "00111100",
    "walk": "00000001",
    "walk, last ignored": "1111000000001100",
    "walk n=6": "1010001011100011111101000111000001010001111011010110011100001101",
    "quarter": "0111000100000100111010111101010111000010110010010001110000010101",
}


def _route(table: str) -> str:
    """Name the route that built the table's program."""
    n = len(table).bit_length() - 1
    program = generator.suffolk(table)
    if len(set(table)) == 1:
        return "constant"
    weights, outputs = projected = input_weights(table, n)
    if program == generator.quarter_sweep(projected):
        return "quarter"
    if program == walk.walk(table, n):
        return "walk"
    return "counted" if program == generator._counted(outputs, weights) else "signed"


def _bad_rows(table: str) -> int:
    """Rows whose page run prints anything but the answer, once."""
    n = len(table).bit_length() - 1
    program = generator.suffolk(table)
    return sum(
        _page_output(program, format(row, f"0{n}b")) != table[row]
        for row in range(len(table))
    )


@contextmanager
def _one_short(module: object) -> Iterator[None]:
    """Make ``module``'s amplified flag read one time too few."""
    amplify: Callable[..., tuple[int, int]] = module.amplify  # type: ignore[attr-defined]

    def short(*args: int, **least: int) -> tuple[int, int]:
        m, k = amplify(*args, **least)
        return m, k - 1

    module.amplify = short  # type: ignore[attr-defined]
    try:
        yield
    finally:
        module.amplify = amplify  # type: ignore[attr-defined]


def test_the_tables_cover_every_route() -> None:
    assert {*map(_route, _TABLES.values())} == {
        "constant",
        "counted",
        "signed",
        "walk",
        "quarter",
    }


@pytest.mark.parametrize("table", _TABLES.values(), ids=_TABLES)
def test_later_passes_print_nothing(table: str) -> None:
    assert _bad_rows(table) == 0


@pytest.mark.parametrize("table", _TABLES.values(), ids=_TABLES)
def test_the_mask_one_read_short_fails(table: str) -> None:
    """The control: a flag that clears too little leaks a print at EOF."""
    with _one_short(walk if _route(table) == "walk" else generator):
        assert _bad_rows(table) > 0


def test_a_record_cut_short_prints_nothing() -> None:
    for table in _TABLES.values():
        n = len(table).bit_length() - 1
        assert _page_output(generator.suffolk(table), "1" * (n - 1)) == ""
