"""Tests for the Stisp Boolean generator."""

import esolangs
from esolangs.languages.stisp import generator
from esolangs.languages.stisp.generator import stisp
from scripts.docs.evidence import construction_boundaries
from tests.generators.generator_sections import named_table
from tests.support.generator_support import (
    assert_saved_rows,
)

#: Every one- and two-input table; a diagram's folding bugs show here first.


def test_the_and_template_is_the_documented_one() -> None:
    assert stisp("0001") == esolangs.generate("Stisp", "0001").source
    assert esolangs.generate("Stisp", "0001").source == (
        "(1 1)->s[]=1;x->s[]=0;($ $)->s[]"
    )

    language = esolangs.Language("Stisp")
    records = construction_boundaries(language.name)
    for witness in records["constant_scalar_to_list_head"]:
        table = witness.table()
        artifact = language.generate(table)
        assert ("($ $)" in artifact.source) == (witness.arity == 2)
        assert_saved_rows(language, artifact, table, range(len(table)))


def test_five_row_atoms_flatten_a_chunk_of_nine_inputs(monkeypatch) -> None:
    """Random tables ship it from n=13; forced at n=10, its atoms still answer."""
    big = named_table(13, "random 1847")
    assert "->f[]->v[(" in stisp(big)
    shorter = len(stisp(big))
    monkeypatch.setattr(generator, "FIVE_ROW_ATOMS", False)
    assert shorter < len(stisp(big))

    table = named_table(10, "random 1847")
    monkeypatch.setattr(generator, "_layout", lambda t: generator._five(t, 10))
    language = esolangs.Language("Stisp")
    artifact = language.generate(table)
    assert artifact.source.endswith("->f[]->v[($ $ $ $ $ $ $ $ $)]")
    # A row from each end of both chunks and atoms cut across a chunk's end.
    rows = [0, 1, 4, 5, 9, 10, 510, 511, 512, 513, 700, 1018, 1023]
    assert_saved_rows(language, artifact, table, rows)


def test_two_row_atoms_answer_every_row_and_shorten(monkeypatch) -> None:
    """Random n=8 ships the two-row atoms; every row answers, off is longer."""
    table = named_table(8, "random 1847")
    language = esolangs.Language("Stisp")
    artifact = language.generate(table)
    assert artifact.source.endswith("->m[$]")
    assert_saved_rows(language, artifact, table, range(len(table)))
    monkeypatch.setattr(generator, "TWO_ROW_ATOMS", False)
    assert len(artifact.source) < len(stisp(table))


def test_walk_catch_alls_answer_every_row_and_never_lengthen(monkeypatch) -> None:
    """Parity and majority walk with catch-alls; switched off, no table shrinks."""
    language = esolangs.Language("Stisp")
    tables = [named_table(n, rule) for n in (5, 8) for rule in ("parity", "majority")]
    on = []
    for table in tables:
        artifact = language.generate(table)
        assert "x->" in artifact.source.split("(")[0]
        assert_saved_rows(language, artifact, table, range(len(table)))
        on.append(len(artifact.source))
    monkeypatch.setattr(generator, "WALK_CATCH_ALLS", False)
    off = [len(stisp(table)) for table in tables]
    assert all(a < b for a, b in zip(on, off, strict=True))
