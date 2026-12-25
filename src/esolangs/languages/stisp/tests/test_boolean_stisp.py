"""Tests for the Stisp Boolean generator."""

import esolangs
from esolangs.languages.stisp.generator import stisp
from scripts.docs.evidence import construction_boundaries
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
