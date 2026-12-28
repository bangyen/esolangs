"""The walk stepped inline, one multiple assignment an input value."""

import pytest

from esolangs.generation.machine import machine
from esolangs.languages.forbin import generator
from tests.support.evaluation import _evaluate


def _count(n: int, rule) -> str:
    return "".join(str(int(rule(row.bit_count(), n))) for row in range(1 << n))


@pytest.mark.parametrize(
    ("table", "program"),
    [
        (
            _count(6, lambda ones, n: 2 * ones > n),
            "main{c,d,e=0,0,1;for _:(*,*,*){a,a,a,a,a,a,a,b=(in 0);"
            "for _:b..0{c,d,e=1,c,!d}}out 0,0,1,1,0,0,0,e;}",
        ),
        (
            _count(6, lambda ones, _: ones % 2),
            "main{c=0;for _:(*,*,*){a,a,a,a,a,a,a,b=(in 0);"
            "for _:1..b{c=!c}}out 0,0,1,1,0,0,0,c;}",
        ),
    ],
)
def test_counting_tables_step_inline(table: str, program: str) -> None:
    """Majority shifts a thermometer of zeros; parity toggles one cell."""
    assert generator.forbin(table) == program
    assert _evaluate("Forbin", program, inputs=6) == table


@pytest.mark.parametrize("n", [3, 5, 7])
def test_every_encoding_answers(n: int) -> None:
    """Each encoding whose steps are copy maps writes a program that answers."""
    table = "".join(str(int(row % 3 == 0)) for row in range(1 << n))
    found = machine(table)
    assert found is not None
    programs = [
        generator._inline_program(found, codes, n)
        for codes in generator._encodings(found)
    ]
    assert any(programs)
    for program in filter(None, programs):
        assert _evaluate("Forbin", program, inputs=n) == table


def test_suffix_widths_reach_six_below_seven_inputs() -> None:
    """The race tries widths the fixed choice would not, mask_inputs' too."""
    assert list(generator._suffix_widths(7)) == [2, 3, 4, 5, 6]
    assert list(generator._suffix_widths(3)) == [2]
    assert generator.mask_inputs(16) in generator._suffix_widths(16)
