"""Tests for the Bruijndejx interpreter."""

import random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.bruijndejx.interpreter import run
from esolangs.languages.bruijndejx.tests import bruijndejx_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model
from tests.support.execution import assert_digit_cap_independent
from tests.support.witness_tables import row_bits


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


@pytest.mark.medium
def test_the_pages_examples_and_binding_rules() -> None:
    # The page's two examples: ``*`` halts (a bare final item), the copier
    # copies, ending on EOF through ``?``'s third argument.
    assert _out("*") == ""
    for bits in ("", "0", "1", "0110"):
        assert _out(r"main = *main\.main/.?;", bits) == bits
    # A name keeps its free index free; ``$`` lets the use site bind it.
    assert _out("Z=*/.; F=[1]; main=* Z [$F] :;") == "0"
    with pytest.raises(HaltError, match="unbound"):
        _out("Z=*/.; F=[1]; main=* Z [F] :;")
    # A huge index stops at the environment's end, not after 10^40 links.
    with pytest.raises(HaltError, match="unbound"):
        _out("main=* [" + "9" * 40 + "].;")
    # Call-by-name: an unused looping argument is never evaluated.
    assert _out("loop=loop; main=loop [*].;") == ""
    assert_digit_cap_independent("Bruijndejx", "9" * 4500 + r" [*\.] .", "", "1")
    # Missing operands are index 0 on the left; missing '.' are appended.
    assert _out("main=* [ ].;") == _out("main=* *[[1]]:;") == ""
    for code, message in (
        ("a=*; a=*", "duplicate"),
        ("main=b", "undeclared"),
        ("x; main=*", "bare expression"),
        ("main=[*", "unclosed"),
    ):
        with pytest.raises(ValueError, match=message):
            _out(code)
    with pytest.raises(HaltError, match="argument"):
        _out("/")
    # Extra arguments pass to the continuation (the author's Truth-machine).
    assert _out("* *.") == ""


def test_deep_lambda_declaration() -> None:
    assert _out("unused=" + "[" * 2000 + "0" + "]" * 2000 + ";main=*;") == ""


@pytest.mark.medium
def test_the_list_answers_at_every_run() -> None:
    """Every row at runs of three to six, with an ignored input at each place."""
    from esolangs.generation.projection import essential_inputs, read_at
    from esolangs.languages.bruijndejx.generator import _list

    rng = random.Random(4)
    dense = "".join(rng.choices("01", k=1 << 4))
    tables = [
        "".join(
            dense[(r >> (low + 1) << low) | (r & ((1 << low) - 1))] for r in range(32)
        )
        for low in range(5)
    ]
    for table in ("".join(rng.choices("01", k=32)), *tables):
        kept = essential_inputs(table, 5)
        reads = [at in kept for at in range(5)]
        for longest in (3, 4, 5, 6):
            program = _list(read_at(table, kept, 5), reads, longest)
            answers = [
                _out(program, "".join(map(str, row_bits(r, 5)))) for r in range(32)
            ]
            assert "".join(answers) == table


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    examples = ["*", r"main = *main\.main/.?;"]
    corpus = [*model.programs(139554, 1500, examples), *generated("Bruijndejx", 1, 60)]
    # Control: a copy whose ``?`` swaps its zero and one branches.
    broken = broken_copy(
        model,
        'nxt = args[0] if bits[ip] == "0" else args[1]',
        'nxt = args[1] if bits[ip] == "0" else args[0]',
    )
    kinds = match_model("Bruijndejx", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"] // 4, kinds["cap"], kinds["err"] // 10) > 50
    assert kinds["caught"] > 60
