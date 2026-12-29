"""Tests for the artppeice interpreter."""

import pytest

from esolangs.exceptions import HaltError, InputExhaustedError, ProgramError
from esolangs.languages.artppeice.interpreter import _Machine, run
from esolangs.languages.artppeice.tests import artppeice_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model

# The page's examples, verbatim.
_XKCD = """00:00:00 -!- four has joined. (4)
00:00:01 -!- four has quit.
00:00:02 <four> chosen by fair dice roll. guaranteed to be random."""
_HELLO = """00:00:00 -!- hello has joined. (Hello, world!)
00:00:01 -!- hello has quit.
00:00:02 <hello> i am a ghost that haunts this channel"""
_CAT = """00:00:00 -!- cat has joined.
00:00:01 -!- cat has quit."""


def _log(*lines: str) -> str:
    return "\n".join("00:00:00 " + line for line in lines)


def _out(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def test_the_xkcd_random_number() -> None:
    assert _out(_XKCD) == "4"


def test_hello_world() -> None:
    assert _out(_HELLO) == "Hello, world!"


def test_the_cat_rereads_each_pass_until_eof() -> None:
    io = ScriptedIO("one  two\nthree\n")
    with pytest.raises(InputExhaustedError):
        run(_CAT, io)
    assert io.getvalue() == "one twothree"


def test_quit_retries_partial_output_before_advancing() -> None:
    class InterruptedOutput(ScriptedIO):
        def print_str(self, text: str) -> None:
            if not self.getvalue():
                super().print_str(text[:1])
                raise HaltError("output interrupted")
            super().print_str(text)

    io = InterruptedOutput()
    machine = _Machine(_HELLO, io)
    machine.step()
    with pytest.raises(HaltError, match="output interrupted"):
        machine.step()
    assert machine.ind == 1
    assert io.getvalue() == "H"
    machine.step()
    assert "hello" not in machine.queues
    machine.step()
    assert machine.halted
    assert io.getvalue() == "Hello, world!"


@pytest.mark.parametrize(
    ("bits", "rules"),
    [("1 1 0", ["1 0", "0", ""])],
)
def test_the_cyclic_tag_encoding(bits: str, rules: list[str]) -> None:
    # The page's joins verbatim; its ``0`` join has no parentheses, so it
    # reads a line.  Its rules read ``-!- <1> bits``, which no form matches;
    # ``<1> bits`` is the evident intent.
    heads = [f"-!- 1 has joined. ({bits})", "-!- 0 has joined."]
    with pytest.raises(ProgramError, match="cannot parse"):
        run(_log(*heads, f"-!- <1> {rules[0]}"), ScriptedIO("\n"))
    machine = _Machine(_log(*heads, *(f"<1> {r}" for r in rules)), ScriptedIO("\n"))
    data = bits.split()
    for _ in range(20):
        machine.step()
        machine.step()
        for rule in rules:
            machine.step()
            if not data:
                assert machine.halted
                return
            if data.pop(0) == "1":
                data += rule.split()
            assert list(machine.queues["1"]) == data
    raise AssertionError("the system did not halt in 20 passes")


@pytest.mark.parametrize(
    ("code", "stdin", "expected"),
    [
        # Rename moves the words; the old name is free again.
        (
            _log(
                "-!- a has joined. (x y)",
                "-!- a has changed nick to b.",
                "-!- a has quit.",
                "-!- b has quit.",
                "<a>",
            ),
            "",
            "x y",
        ),
        # Renaming to itself, a missing queue, and a comment are nothing.
        (
            _log(
                "-!- a has joined. (x)",
                "-!- a has changed nick to a.",
                "-!- z has changed nick to a.",
                "* a waves",
                "-!- a has quit.",
                "<a>",
            ),
            "",
            "x",
        ),
        # Renaming onto an existing queue halts before the quit: the
        # author's Talk-page ruling.
        (
            _log(
                "-!- a has joined. (x)",
                "-!- b has joined. (y)",
                "-!- a has changed nick to b.",
                "-!- a has quit.",
            ),
            "",
            "",
        ),
        # A join reads only when it creates; quit text prints as written.
        (
            _log(
                "-!- a has joined.",
                "-!- a has joined.",
                "-!- a has quit. (  spaced  out )",
                "-!- a has quit.",
                "<a>",
            ),
            "\t1   2 \n",
            "  spaced  out ",
        ),
        # The dequeued word names the target; an empty payload still moves it.
        (
            _log(
                "-!- s has joined. (t s)",
                "-!- t has joined. ()",
                "<s> 1 2",
                "<s>",
                "-!- t has quit.",
                "-!- s has quit.",
                "<s>",
            ),
            "",
            "1 2",
        ),
    ],
)
def test_rulings(code: str, stdin: str, expected: str) -> None:
    assert _out(code, stdin) == expected


@pytest.mark.parametrize(
    ("code", "steps"),
    [
        # The loop wraps: (q q) survives two dequeues and halts on the third.
        (_log("-!- q has joined. (q q)", "<q>"), 6),
        (_log("<q> w"), 1),  # missing source
    ],
)
def test_halts(code: str, steps: int) -> None:
    machine = _Machine(code, ScriptedIO())
    for _ in range(steps - 1):
        machine.step()
    assert not machine.halted
    machine.step()
    assert machine.halted


@pytest.mark.parametrize(
    ("code", "error", "message"),
    [
        ("", ProgramError, "no instructions"),
        ("0:00:00 <a> b", ProgramError, "cannot parse"),
        (_log("-!- a has joined."), InputExhaustedError, None),
    ],
)
def test_errors(code: str, error: type[Exception], message: str | None) -> None:
    with pytest.raises(error, match=message):
        _out(code)


@pytest.mark.medium
def test_a_packed_lookup_shares_the_inputs_queues() -> None:
    """Every row at 4 to 8 inputs, an ignored one between and few patterns too."""
    import random

    from esolangs.generation.projection import input_weights
    from esolangs.languages.artppeice import generator
    from tests.support.evaluation import _evaluate

    rng = random.Random(31)
    tables = [
        "".join(rng.choice("01") for _ in range(1 << bits)) for bits in (4, 5, 7, 8)
    ]
    # Input 2 of 6 is ignored; the last table has two patterns of four entries.
    tables.append("".join(tables[1][at : at + 8] * 2 for at in range(0, 32, 8)))
    tables.append("0110" * 7 + "1001" + "0110" * 8)
    for table in tables:
        bits = len(table).bit_length() - 1
        program = generator._packed(*input_weights(table, bits))
        assert program is not None
        assert _evaluate("artppeice", program, inputs=bits) == table


@pytest.mark.medium
def test_a_paired_lookup_keeps_the_queues_names() -> None:
    """Every row at 3 to 9 inputs, an ignored one between and few patterns too."""
    import random

    from esolangs.generation.projection import input_weights
    from esolangs.languages.artppeice import generator
    from tests.support.evaluation import _evaluate

    rng = random.Random(37)
    tables = [
        "".join(rng.choice("01") for _ in range(1 << bits)) for bits in (3, 4, 6, 8, 9)
    ]
    # Input 2 of 7 is ignored; the last table has two patterns of two entries.
    tables.append("".join(tables[2][at : at + 16] * 2 for at in range(0, 64, 16)))
    tables.append("0110" * 7 + "1001" + "0110" * 8)
    for table in tables:
        bits = len(table).bit_length() - 1
        program = generator._paired(*input_weights(table, bits))
        assert program is not None
        assert "changed nick" not in program
        assert _evaluate("artppeice", program, inputs=bits) == table


def test_an_inputs_word_queue_is_fed_after_the_hit() -> None:
    """Its read empties it, so the hit's ``M`` comes first with no ``<a> Z a``."""
    import random

    from esolangs.generation.projection import input_weights
    from esolangs.languages.artppeice import generator
    from tests.support.evaluation import _evaluate

    rng = random.Random(41)
    table = "".join(rng.choice("01") for _ in range(1 << 7))
    for emit, sink, hit in (
        (generator._paired, "Z", "<1> M"),
        (generator._packed, "0", "<T> M"),
    ):
        program = emit(*input_weights(table, 7))
        assert program is not None
        lines = [line[9:] for line in program.split("\n")]
        assert f"<a> {sink} a" not in lines
        assert lines.index(hit) < lines.index(f"<E> {sink} a")
        assert _evaluate("artppeice", program, inputs=7) == table


@pytest.mark.medium
def test_negative_weights_count_the_zeros() -> None:
    """a < b takes b's bits off a's, an ignored input before and between."""
    from esolangs.generation.projection import input_weights
    from esolangs.languages.artppeice import generator
    from tests.support.evaluation import _evaluate

    table = "".join(str(int((row >> 3 & 3) < (row & 3))) for row in range(64))
    program = generator._summed(*input_weights(table, 6))
    assert program is not None
    assert "1 has changed nick to 0" in program
    assert _evaluate("artppeice", program, inputs=6) == table


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-25) agrees on random, mutated and generated programs."""
    corpus = [
        *model.programs(201757, 1500, [_XKCD, _HELLO, _CAT]),
        *generated("artppeice", 1, 60),
    ]
    # Control: a copy whose join replaces a queue that already exists.
    broken = broken_copy(
        model,
        "if a in vars_:\n                    continue\n                if b is None:",
        "if b is None:",
    )
    kinds = match_model("artppeice", model.run, corpus, 3000, control=broken)
    assert min(kinds["ok"], kinds["cap"], kinds["err"], kinds["eof"]) > 30
    assert kinds["caught"] > 100
