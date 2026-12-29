"""INTERCAL lays logical statements across valid token boundaries."""

import random

import pytest

import esolangs
from esolangs import run, serialization
from esolangs.generation.grid import grid_width
from esolangs.generation.machine import machine
from esolangs.generation.template import TemplateLayout
from esolangs.generation.wrap import balance_score
from esolangs.languages.intercal.generator import (
    _intercal_tokens,
    _walked,
    _wrap_layout,
    balance_intercal,
    intercal,
)
from tests.support.evaluation import _evaluate


def test_intercal_token_floor_and_wrapped_corpus_size() -> None:
    assert max(map(len, intercal("0110", 1).splitlines())) == 6
    assert sum(len(intercal(format(value, "08b"), 1)) for value in range(256)) == 28257


@pytest.mark.parametrize("width", [1, 6, 40])
@pytest.mark.parametrize("restored", [False, True])
def test_intercal_wrapped_template_keeps_public_provenance(
    width: int, *, restored: bool
) -> None:
    table = "0110"
    template = esolangs.generate("INTERCAL", table, width=width)
    if restored:
        template = serialization.from_json(
            "INTERCAL", serialization.to_json("INTERCAL", template)
        )
    shapes = set()
    for row, expected in enumerate(table):
        bits = list(map(int, format(row, "02b")))
        program = esolangs.Language("INTERCAL").instantiate(
            template, bits, truth_table=table
        )
        shapes.add(tuple(map(len, program.source.splitlines())))
        assert (
            esolangs.read_answer("INTERCAL", run("INTERCAL", program).unwrap().output)
            == expected
        )
    assert len(shapes) == 1
    with pytest.raises(esolangs.TemplateError, match="is not the template"):
        esolangs.Language("INTERCAL").instantiate(template, [0, 1], truth_table="1001")


def _fit_width_oracle(default: str) -> int:
    """Return the best side over every width a token run or row can fit."""
    maximum = grid_width(default) - 1
    widths = {1}
    for line in default.splitlines():
        if len(line) <= maximum:
            widths.add(len(line))
        tokens = _intercal_tokens(line)
        for start in range(len(tokens)):
            used = 0
            for token in tokens[start:]:
                used = used + 1 + len(token) if used else len(token)
                if used > maximum:
                    break
                widths.add(used)
    return min(
        balance_score(layout)[0]
        for layout in [
            default,
            *(_wrap_layout(TemplateLayout(default, ()), w).source for w in widths),
        ]
    )


@pytest.mark.parametrize("seed", range(4))
def test_balance_stays_within_five_percent_of_every_fit_width(seed: int) -> None:
    rng = random.Random(seed)
    for inputs in (1, 2, 3, 4, 5):
        table = format(rng.getrandbits(1 << inputs), f"0{1 << inputs}b")
        balanced = esolangs.generate("INTERCAL", table, balance=True)
        default = esolangs.generate("INTERCAL", table)
        assert balance_score(balanced.source)[0] <= 1.05 * _fit_width_oracle(
            default.source
        )
        for row, expected in enumerate(table):
            bits = list(map(int, format(row, f"0{inputs}b")))
            program = esolangs.Language("INTERCAL").instantiate(
                balanced, bits, truth_table=table
            )
            answer = run("INTERCAL", program).unwrap().output
            assert esolangs.read_answer("INTERCAL", answer) == expected


@pytest.mark.parametrize(
    ("n", "side"), [(7, 27), pytest.param(8, 33, marks=pytest.mark.medium)]
)
def test_balance_packs_short_statements_into_shared_rows(n: int, side: int) -> None:
    """Seed n: statements start at DO/PLEASE, so a row holds several."""
    table = format(random.Random(n).getrandbits(1 << n), f"0{1 << n}b")
    balanced = esolangs.generate("INTERCAL", table, balance=True)
    assert balance_score(balanced.source)[0] == side
    # The walk of two adjacent ones stores a move a statement; the words with
    # shared subtrees are shorter, so the walk is balanced directly.
    moves = "".join(str(int("11" in f"{row:b}")) for row in range(1 << 9))
    found = machine(moves)
    assert found is not None
    packed = balance_intercal(_walked(found, 9, range(9))).source
    assert any(
        row.count("DO ") + row.count("PLEASE ") > 1 for row in packed.splitlines()
    )
    assert _evaluate("INTERCAL", balanced, inputs=n) == table
