"""Table semantics through the public source-binding path."""

from itertools import product

import pytest

from esolangs import generate, run
from esolangs.languages.trml.generator import _NAMES, _fold
from esolangs.operations.instantiation import instantiate
from tests.support.witness_tables import mod3_narrow


@pytest.mark.medium
@pytest.mark.parametrize(
    "table",
    [
        "00000000",
        "00001111",
        "00010111",
        "01101001",
        # Trees: with constant subtables, and with a skipped first and last bit.
        "0001000101111011",
        "0001001101010111" * 2,
        "".join(bit * 2 for bit in "0101011001101010"),
        mod3_narrow(6),
    ],
)
def test_folded_and_wrapped_templates(table: str) -> None:
    native = generate("Trml", table)
    wrapped = generate("Trml", table, width=11)
    arity = len(table).bit_length() - 1
    for ordinal, bits in enumerate(product((0, 1), repeat=arity)):
        for template in (native, wrapped):
            program = instantiate("Trml", template, bits)
            result = run("Trml", program, stdin="unused").unwrap()
            assert result.output == table[ordinal]
            assert result.input_reads == 0


def test_repeated_subtrees_take_one_name_each() -> None:
    """Narrow tables stay poly n: one name a distinct subtable at most."""
    source = str(generate("Trml", mod3_narrow(16)).source)
    assert len(source) == 325
    description = source.split("$")[0]
    names = [line[0] for line in description.split(";") if line[1:2] == ":"]
    assert len(names) == len(set(names))
    # Positive control: swapping the two kept children changes answers.
    broken = source.replace("0:(a)", "0:(b)").replace("1:(b)", "1:(a)")
    rows = [f"{row:016b}" for row in (1, 2, 5, 300, 65535)]

    def answers(text: str) -> list[str]:
        filled = []
        for row in rows:
            program = text
            for bit in row:
                program = program.replace("@", bit, 1)
            filled.append(run("Trml", program).unwrap().output)
        return filled

    table = mod3_narrow(16)
    assert answers(source) == [table[int(row, 2)] for row in rows]
    assert answers(broken) != answers(source)


def test_names_are_distinct_visible_characters() -> None:
    assert len(set(_NAMES)) == len(_NAMES)
    assert all(name.isprintable() and not name.isspace() for name in _NAMES)


@pytest.mark.parametrize(
    ("table", "rules"),
    [
        ("01", "0;$"),
        ("10", "00:1;01:0;$0"),
        ("0110", "00:0;01:1;10:1;11:0;$"),
        ("1001", "00:1;01:0;10:0;11:1;$"),
        ("0000", "00:0;01:0;$0"),
        ("0010", "00:0;01:0;10:1;11:0;$"),
        ("01101000", None),
    ],
)
def test_a_fold_keeps_only_the_rows_it_meets(table: str, rules: str | None) -> None:
    assert _fold(table, bare=True) == rules
