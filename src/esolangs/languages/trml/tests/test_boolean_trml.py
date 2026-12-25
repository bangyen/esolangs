"""Table semantics through the public source-binding path."""

from itertools import product

import pytest

from esolangs import generate, run
from esolangs.languages.trml import generator
from esolangs.operations.instantiation import instantiate
from tests.support.witness_tables import mod3_narrow


@pytest.mark.medium
def test_folded_and_wrapped_templates() -> None:
    for table in [
        "00000000",
        "00001111",
        "00010111",
        "01101001",
        # Trees: with constant subtables, and with a skipped first and last bit.
        "0001000101111011",
        "0001001101010111" * 2,
        "".join(bit * 2 for bit in "0101011001101010"),
        mod3_narrow(6),
    ]:
        native = generate("Trml", table)
        wrapped = generate("Trml", table, width=11)
        arity = len(table).bit_length() - 1
        for ordinal, bits in enumerate(product((0, 1), repeat=arity)):
            for template in (native, wrapped):
                program = instantiate("Trml", template, bits)
                result = run("Trml", program, stdin="unused").unwrap()
                assert result.output == table[ordinal], (table, ordinal)
                assert result.input_reads == 0


def _filled(source: str, row: str) -> str:
    for bit in row:
        source = source.replace("@", bit, 1)
    return run("Trml", source).unwrap().output


def test_repeated_subtrees_take_one_name_each() -> None:
    """Narrow tables stay poly n: one name a distinct subtable at most."""
    # The state walk is shorter still.
    table = mod3_narrow(16)
    source = generator._tree(table, 16).source
    assert len(source) < 400
    description = source.split("$")[0]
    names = [line[0] for line in description.split(";") if line[1:2] == ":"]
    assert len(names) == len(set(names))
    rows = [f"{row:016b}" for row in (1, 2, 5, 300, 65535)]
    answers = [table[int(row, 2)] for row in rows]
    assert [_filled(source, row) for row in rows] == answers
    # Positive control: swapping the two kept children changes answers.
    broken = source.replace("0:(a)", "0:(b)").replace("1:(b)", "1:(a)")
    assert [_filled(broken, row) for row in rows] != answers


def test_each_route_answers_every_row() -> None:
    """The third ignores its first input, the last its second below a one."""
    tables = "01101001", "0001001101010111", "0000101100001011" * 2, "00010101"
    for table in tables:
        n = len(table).bit_length() - 1
        routes = (
            generator._rows(table, n),
            generator._tree(table, n),
            generator._walk(table, n),
        )
        for layout in routes:
            assert layout is not None
            for row, answer in enumerate(table):
                assert _filled(layout.source, f"{row:0{n}b}") == answer


def test_names_are_distinct_visible_characters() -> None:
    assert len(set(generator._NAMES)) == len(generator._NAMES)
    assert all(name.isprintable() and not name.isspace() for name in generator._NAMES)
