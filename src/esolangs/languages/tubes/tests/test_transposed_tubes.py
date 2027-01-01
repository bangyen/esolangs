"""The transposed junction block: every row of a random n=8 table, and its controls."""

import hashlib

import esolangs
from esolangs.languages.tubes.interpreter import run
from esolangs.languages.tubes.transposed import transposed
from esolangs.runtime.io import ScriptedIO

#: A dense n=8 table no other route draws as small.
_TABLE = "".join(
    "01"[hashlib.sha256(bytes([row])).digest()[0] & 1] for row in range(256)
)


def _wrong(program: str, table: str) -> int:
    """Return how many rows ``program`` answers wrong or leaves input unread."""
    wrong = 0
    for row in range(len(table)):
        io = ScriptedIO(f"{row:08b}")
        try:
            run(program, io)
        except esolangs.EsolangError:  # the language's own halt is a wrong row
            wrong += 1
            continue
        wrong += io.getvalue() != table[row] or io.progress() != 8
    return wrong


def test_the_block_answers_every_row_and_its_mechanisms_matter() -> None:
    table = _TABLE
    program = transposed(table)
    assert program is not None
    rows = program.split("\n")
    assert (len(rows), max(map(len, rows))) == (24, 22)
    assert _wrong(program, table) == 0
    # The X1 cell left 0, as the double exits' answers need it: a1 goes.
    assert _wrong(program.replace("▶◉◉◉═◉", "▶◉◉◉═─"), table) > 50
    # The adder on the even lanes: every end swaps.
    swap = {"◉": "─", "─": "◉"}
    swapped = "\n".join(
        row[:19] + swap.get(row[19], row[19]) + row[20:] if row[20:21] == "┤" else row
        for row in rows
    )
    assert _wrong(swapped, table) > 50


def test_only_n8_races_it() -> None:
    assert transposed("01" * 64) is None
    assert esolangs.generate("Tubes", _TABLE).source == transposed(_TABLE)
