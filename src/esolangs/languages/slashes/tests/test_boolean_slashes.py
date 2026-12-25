"""Constant roots and template recognition for ///."""

import random

import pytest

import esolangs
from esolangs.generation.wrap import balance_score
from esolangs.languages.slashes import generator as boolean
from esolangs.languages.slashes.tests.template_shape import _is_unfilled_template
from tests.support.evaluation import _evaluate


def test_constant_recognizer_does_not_reserve_other_literal_dollars(
    subtests: pytest.Subtests,
) -> None:
    for suffix in ["", "0", "$", "$2", "$x0", "ab0"]:
        with subtests.test(suffix=suffix):
            assert not _is_unfilled_template("/a///b//" + suffix)


def test_former_all_ignored_layout_is_not_a_template() -> None:
    program = boolean._IGNORE + boolean._UNARY + boolean._DECODE + "X$>qA"
    assert not hasattr(boolean, "_CONSTANT")
    assert not _is_unfilled_template(program)


def test_filled_slots_are_not_a_template() -> None:
    # No $ in the slots: a and b are filled values, not template slots,
    # even when the rest of the string is canonical.
    program = boolean._UNARY + boolean._SWEEP * 4 + boolean._DECODE + "ab>qAqAqAqA"
    assert not _is_unfilled_template(program)


def test_more_ignored_slots_than_slots_is_a_program_not_a_template() -> None:
    # Two X in a three-character slot list once shifted by -1 and raised.
    program = boolean._UNARY + boolean._DECODE + "$XX>qAqB"
    assert not _is_unfilled_template(program)
    assert isinstance(esolangs.run("///", program).unwrap().output, str)


def test_partly_filled_constant_still_requires_its_remaining_input() -> None:
    assert _is_unfilled_template("/a$b//1")
    assert esolangs.run("///", "$0").unwrap().output == "$0"


def test_balanced_side_is_square_at_n8(monkeypatch) -> None:
    """Seed 8 folds to a 26-wide side behind the newline rule.

    Out of sharing symbols, the rules already made are kept, and the table
    still answers.
    """
    table = format(random.Random(8).getrandbits(256), "0256b")
    balanced = esolangs.generate("///", table, balance=True)
    assert balance_score(balanced.source)[0] == 26
    assert balanced.source.startswith("/\n//")
    small = format(random.Random(8).getrandbits(64), "064b")
    assert boolean._shared(small)[0]
    # The signed sums' marks take these symbols too.
    monkeypatch.setattr(boolean, "signed_lookups", lambda _: [])
    monkeypatch.setattr(boolean, "_SYMBOLS", "c")
    monkeypatch.setattr(boolean, "_IDEOGRAPHS", range(0))
    rules, grown = boolean._shared(small)
    literal = small.replace("0", "qA").replace("1", "qB")
    assert rules.count("/") == 3
    assert len(rules) + len(grown) < len(literal)
    partial = esolangs.generate("///", small)
    assert _evaluate("///", partial, inputs=6) == small


def test_ignored_markers_must_prefix_their_own_slot() -> None:
    for slots in ("XX$$", "$XX$", "X$$X", "$$XX"):
        program = boolean._IGNORE + boolean._UNARY + boolean._DECODE + slots + ">qA"
        assert not _is_unfilled_template(program)


def test_a_run_spells_exactly_its_sweeps() -> None:
    """The rules leave ``count`` sweeps and are never longer than the run."""
    from esolangs.languages.slashes.tests.template_shape import _expand

    for count in [1, 9, 10, 37, 255, 1013, 65536]:
        rules, run = boolean._run(count)
        assert _expand(rules + run)[0] == "S" * count, count
        assert len(rules) + len(run) <= count


@pytest.mark.parametrize("sixes", [True, False])
def test_symbols_outlast_ascii(monkeypatch, *, sixes: bool) -> None:
    """Past the ASCII symbols a name is a Latin-1 letter, a subtable's an ideograph."""
    if not sixes:
        monkeypatch.setattr(boolean, "_sixes", lambda bits: ("", "qA" * len(bits)))
    n = 14
    table = format(random.Random(1847).getrandbits(1 << n), f"0{1 << n}b")
    template = esolangs.generate("///", table)
    past = [ord(char) for char in template.source if not char.isascii()]
    assert past
    assert max(past) < 0x100 if sixes else min(past) in boolean._IDEOGRAPHS
    for row in (0, 9321, (1 << n) - 1):
        bits = [int(c) for c in f"{row:0{n}b}"]
        program = esolangs.Language("///").instantiate(template, bits)
        assert esolangs.run("///", program).unwrap().output == table[row]
