"""Table semantics through the public source-binding path."""

from itertools import product
from random import Random

import pytest

from esolangs import generate, run
from esolangs.languages.trml import generator
from esolangs.languages.trml.generator import _NAMES, _fold
from esolangs.operations.instantiation import instantiate
from tests.support.generator_support import assert_halves_in_step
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


def test_repeated_subtrees_take_one_name_each(monkeypatch: pytest.MonkeyPatch) -> None:
    """Narrow tables stay poly n: one name a distinct subtable at most."""
    # The state walk is shorter still (52 chars); this pins the other routes.
    monkeypatch.setattr(generator, "machine", lambda _: None)
    # Alternate inputs weigh 1 and -1, which ships the counted list.
    assert len(str(generate("Trml", mod3_narrow(16)).source)) == 99
    monkeypatch.setattr(generator, "signed_sums", lambda _: [])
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


def test_a_fold_keeps_only_the_rows_it_meets() -> None:
    for table, rules in [
        ("01", "0;$"),
        ("10", "00:1;01:0;$0"),
        ("0110", "00:0;01:1;10:1;11:0;$"),
        ("1001", "00:1;01:0;10:0;11:1;$"),
        ("0000", "00:0;01:0;$0"),
        ("0010", "00:0;01:0;10:1;11:0;$"),
        ("01101000", None),
    ]:
        assert _fold(table, bare=True) == rules, table


@pytest.mark.parametrize(("n", "kind"), [(9, "Q"), (12, "R"), (16, "S")])
def test_a_wide_node_spends_one_character_on_its_forks(n: int, kind: str) -> None:
    """A bit leaves the node over one bit less, down to ``P``."""
    table = f"{Random(n).getrandbits(1 << n):0{1 << n}b}"
    template = generate("Trml", table)
    rules, _, tree = template.source.partition("$")
    assert f"{kind}(a)(b)(c)(d)" in rules
    # One node character a name at most, where a fork each took as many.
    assert sum(map(tree.count, "PQRS")) < len(tree) // 2 - 16
    if n == 9:
        for row in (0, 170, 511):
            program = instantiate("Trml", template, [int(bit) for bit in f"{row:09b}"])
            assert run("Trml", program).unwrap().output == table[row]


def test_interchangeable_inputs_delete_answers_behind_the_bits() -> None:
    """Majority of 12 is 68 chars; a class of weight 5 deletes five answers."""
    majority = "".join(str(int(2 * r.bit_count() > 12)) for r in range(1 << 12))
    assert len(str(generate("Trml", majority).source)) == 68
    # Inputs 0, 2, 4, 6 and 1, 3, 5, 7 of 9, input 8 ignored: every row.
    answers = "0010110100111010001101011"
    table = "".join(
        answers[(r >> 1 & 0xAA).bit_count() * 5 + (r >> 1 & 0x55).bit_count()]
        for r in range(512)
    )
    source = str(generate("Trml", table).source)
    assert "F1M(a)(b)(c)(d)(e):M;" in source
    assert source.startswith("D(a):;")
    for r in range(512):
        program = source
        for bit in f"{r:09b}":
            program = program.replace("@", bit, 1)
        assert run("Trml", program).unwrap().output == table[r]


def test_two_numbers_are_read_in_step() -> None:
    assert_halves_in_step("Trml", 111)
