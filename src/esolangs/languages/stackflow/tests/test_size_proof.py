"""Check the emitted witnesses and every raced layout."""

from random import Random

import pytest

from esolangs import Language
from esolangs._bindings import fill_spans
from esolangs.languages.stackflow import _text, generator
from esolangs.languages.stackflow.interpreter import run
from esolangs.languages.stackflow.stored import stored_table
from esolangs.languages.stackflow.tests.resource_witnesses import (
    cyclic,
    resource_tables,
)
from esolangs.runtime.io import ScriptedIO


@pytest.mark.parametrize("n", range(1, 13))
def test_emitted_witness_answers(n: int) -> None:
    table = resource_tables(n)[0]
    language = Language("StackFlow")
    template = language.generate(table)
    for row in {table.index("0"), table.index("1"), len(table) // 2, len(table) - 1}:
        bits = [int(bit) for bit in f"{row:0{n}b}"]
        io = ScriptedIO()
        run(language.instantiate(template, bits).source, io)
        assert io.getvalue() == table[row] + "\n"


@pytest.mark.medium
def test_stored_table_answers_every_row() -> None:
    for ignored in [(), (0, 1), (3,), (6, 7), (0, 4, 7), (1, 4)]:
        n = 8
        used = [i for i in range(n) if i not in ignored]
        rng = Random(len(ignored))
        sub = "".join(rng.choice("01") for _ in range(1 << len(used)))
        rows = [[row >> (n - 1 - i) & 1 for i in range(n)] for row in range(1 << n)]
        table = "".join(
            sub[int("".join(str(bits[i]) for i in used), 2)] for bits in rows
        )
        for low in (1, 2, 3):
            layout = stored_table(table, n, used, low)
            assert len(layout.spans) == n
            # One pair for every input, read or ignored.
            assert set(layout.setters) <= {("0", "1")}
            for row, bits in enumerate(rows):
                io = ScriptedIO()
                run(fill_spans(layout.source, layout.setters, bits, layout.spans), io)
                assert io.getvalue() == table[row] + "\n"


def test_names_beyond_width_63(monkeypatch: pytest.MonkeyPatch) -> None:
    # A unary alphabet brings the old width limit within an executable diagram.
    from esolangs._bindings import TEMPLATE_CHAR

    monkeypatch.setattr(_text, "POOL", ["!"])
    monkeypatch.setattr(generator, "POOL", ["!"])
    table = cyclic(10)
    layout = generator._layout(table)
    assert "`" + "!" * 64 + "`" in layout.source
    for bit in "01":
        row = table.index(bit)
        src = layout.source
        for b in f"{row:010b}":
            src = src.replace(TEMPLATE_CHAR, b, 1)
        io = ScriptedIO()
        run(src, io)
        assert io.getvalue() == bit + "\n"
