"""Check the emitted cyclic witness and its histogram beyond materializable tables."""

from collections import Counter

import pytest

from esolangs import Language
from esolangs.languages.stackflow import generator
from esolangs.languages.stackflow.interpreter import run
from esolangs.languages.stackflow.proof_formulas import _bdd_size, size_terms
from esolangs.languages.stackflow.tests.resource_witnesses import resource_tables
from esolangs.runtime.io import ScriptedIO


@pytest.mark.parametrize("n", range(1, 13))
def test_emitted_cyclic_witness(n: int) -> None:
    table = resource_tables(n)[0]
    language = Language("StackFlow")
    template = language.generate(table)
    bound = size_terms(n, "")["S"]
    assert len(template.source) == bound if n <= 8 else len(template.source) <= bound
    for row in {table.index("0"), table.index("1"), len(table) // 2, len(table) - 1}:
        bits = [int(bit) for bit in f"{row:0{n}b}"]
        io = ScriptedIO()
        run(language.instantiate(template, bits).source, io)
        assert io.getvalue() == table[row] + "\n"


def test_names_beyond_width_63(monkeypatch: pytest.MonkeyPatch) -> None:
    # A unary alphabet brings the old width limit within an executable diagram.
    from esolangs._bindings import TEMPLATE_CHAR

    monkeypatch.setattr(generator, "_POOL", ["!"])
    table = resource_tables(10)[0]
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


def _extra(counts: Counter[int]) -> int:
    # Each exhausted width adds a character to every remaining mention.
    total = threshold = 0
    capacity = 1
    while True:
        capacity *= len(generator._POOL)
        threshold += capacity
        if threshold >= sum(counts.values()):
            return total
        skip = threshold
        for uses, names in sorted(counts.items(), reverse=True):
            covered = min(skip, names)
            total += uses * (names - covered)
            skip -= covered


@pytest.mark.parametrize("n", [7, 11, 12, 19, 20, 37, 38, 415, 416, 521, 1034])
def test_cyclic_histogram(n: int) -> None:
    counts: Counter[int] = Counter()
    p = 1 << (n - 2)
    height = 1
    c = 2
    rules = 42 + len(str(n + 2))
    while (c + 2) ** 2 - 2 <= p // 2:
        counts[1 + 2 * (c + 2)] += c
        rules += 2 * c * (42 + len(str(height + 2)))
        height += 1
        p //= 2
        c = (c + 2) ** 2 - 2
    # The two half-lists are individually injective, even when they overlap.
    assert c <= p < 2 * c**2
    full, partial = divmod(p, c)
    counts[1 + full] += c - partial
    counts[2 + full] += partial
    rules += 2 * c * (42 + len(str(height + 2)))
    counts[2] += p - 1
    for h in range(height + 1, n):
        rules += (1 << (n - h)) * (42 + len(str(h + 2)))
    fixed = 252 + 89 * n + 2 * (n + 3)
    fixed += 2 * sum(len(str(i)) - 1 for i in range(1, n + 5))
    leaves = 4 * (26 + len(str(n + 3)) + len(str(n + 4)))
    second = _extra(counts)
    counts[2] += 1
    assert _bdd_size(n) == fixed + rules + leaves + second + _extra(counts)


def test_packed_columns_halt_on_a_bit_stack_2_never_holds() -> None:
    """With input 0 ignored, stack 2 halts on a bit no node puts there.

    Ones only where the top three read inputs are zero leave every decoder
    node's odd half constant ``0``, so ``1`` gets the halt rule.  The default
    layout wins this table; every raced candidate must still compute it.
    """
    import random

    from esolangs._bindings import fill_spans

    rng = random.Random(1847)
    half = "".join(
        "1" if not row >> 7 and rng.random() < 0.5 else "0" for row in range(1024)
    )
    table = half * 2
    layout = generator._packed_columns(table, 3, 2)
    assert len(layout.spans) == 11
    setters = layout.setters or (("0", "1"),) * 11
    for row in range(2048):
        bits = [int(b) for b in f"{row:011b}"]
        io = ScriptedIO()
        run(fill_spans(layout.source, setters, bits, layout.spans), io)
        assert io.getvalue() == table[row] + "\n"
