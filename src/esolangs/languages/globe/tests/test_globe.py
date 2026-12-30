"""Tests for the Globe interpreter, from the page (rev. 165023)."""

from pathlib import Path

import pytest

import esolangs
from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.globe.interpreter import _Machine, run
from esolangs.languages.globe.tests import globe_model as model
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.oracle_support import broken_copy, generated, match_model


def _output(code: str, stdin: str = "") -> str:
    io = ScriptedIO(stdin)
    run(code, io)
    return io.getvalue()


def _string_after(code: str, steps: int) -> str:
    machine = _Machine(code, ScriptedIO())
    for _ in range(steps):
        machine.step()
    return "".join(machine.names[symbol] for symbol in machine.state[1])


def test_replacements_flatten() -> None:
    # The page: replacing "a" with "cd" and "b" with "e" in "ab" gives "cde".
    assert _string_after("ab A\nA0a:cd\nA0b:e\nA0:$", 1) == "cde"
    # In B only d is odd, so only an e after it becomes f, which C prints.
    code = "ab A\nA0a:cd\nA0b:e\nA0:B\nB0d:d@1\nB1e:f\nB1:C\nB0:$!\n"
    code += "C0f:f@1\nC1:$+!\nC0:$!"
    assert _output(code) == "\x01"


def test_a_symbol_sees_the_parity_of_odd_symbols_before_it() -> None:
    code = "aaba A\nA0a:x@1\nA1a:y@1\nA0b:z\nA1b:w\nA1:$"
    assert _string_after(code, 1) == "xyzx"


def test_width_depends_on_the_state() -> None:
    # a is odd in A only: in B the second a sees an even count.
    code = "aa A\nA0a:a@1\nA0:B\nB0a:p\nB1a:q\nB0:$"
    assert _string_after(code, 2) == "pp"
    assert (
        _string_after("aa A\nA0a:a@1\nA1a:a@1\nA0:B\nB0a:p@1\nB1a:q@1\nB0:$", 2) == "pq"
    )


def test_the_state_follows_the_parity_of_all_odd_symbols() -> None:
    code = "ab{} A\nA0a:a@1\nA0b:b@1\nA1b:b@1\nA0:$+!\nA1:$++!"
    assert _output(code.format("")) == "\x01"
    assert _output(code.format("a"), "") == "\x02"


def test_omitted_replacements_leave_symbol_and_state_unchanged() -> None:
    # A0B:B and A0:A are the page's examples of omittable replacements.
    assert _string_after("AB A\nA0A:C\nA1:$", 3) == "CB"
    # B is kept, so it is odd in B and B1 prints 2.
    assert _output("AB A\nA0A:C\nA0:B\nB0B:B@1\nB1:$++!\nB0:$!") == "\x02"
    # Both a are odd: A0 is omitted, so A runs again on the second a alone.
    assert _output("aa A\nA0a:@1\nA1a:a@1\nA1:$++!") == "\x02"


def test_wildcards_cover_the_named_states() -> None:
    code = "a S₁\n-₋0a:b\nS₁0:T\nT0:U₇\nU₇0:$"
    assert _string_after(code, 1) == "b"
    assert _string_after("a S₁\nS₋0a:aa\nS₁0:S\nS0:T\nT0:$", 3) == "aaaa"
    # A bare - has the null subscript, so it misses S₁.
    assert _string_after("a S₁\n-0a:aa\nS₁0:S\nS0:$", 2) == "aa"


def test_the_counter_prints_and_resets() -> None:
    assert _output("a A\nA0:B+++!\nB0:$!") == "\x03\x00"


def test_comments_and_subscripts() -> None:
    code = "  # a comment\nA₁₂A₁ S₉\nS₉0A₁₂:@1\nS₉1A₁₂:@1\nS₉1:$+!"
    assert _output(code) == "\x01"


def test_question_skips_later_reads_and_swaps_the_next_step() -> None:
    # Each read swaps B's rules to B1.  Reading \x01 skips the second ?, so
    # C keeps its rules; reading \x00 does not, and \x05 swaps C's.
    code = "a A\nA0:B?\nB0:C+!\nB1:C?\nC0:$++!\nC1:$+++!"
    assert _output(code, "\x01\x05") == "\x02"
    assert _output(code, "\x00\x05") == "\x03"


def test_question_at_eof_does_nothing() -> None:
    assert _output("a A\nA0:B?\nB0:$+!\nB1:$++!", "") == "\x01"


def test_the_halt_state_ends_the_run_at_once() -> None:
    assert _output("a $") == ""


def test_the_counter_above_255_aborts() -> None:
    with pytest.raises(HaltError):
        run("a A\nA0:$" + "+" * 256, ScriptedIO())


@pytest.mark.parametrize(
    "code",
    [
        "",
        "a",
        " A",
        "a A B",
        "a1 A",
        "a A\nA0a",
        "a A\nA2a:b",
        "a A\n$0:A",
        "a A\nA0a:b\nA0a:c",
        "a A\n-0a:b\nA0a:c",
        "a A\nA0a:b@1\nA1a:c",
        "a A\nA0a:b@1\nA1a:c@0",
        "a A\nA0:-",
        "a A\n-0:B",
        "a A\nA0:B!?+",
        "a A\nA0:B?\nB0a:a@1",
        "a A\nA0a:b c",
        "a A\nA0ab:c",
    ],
)
def test_malformed_programs_raise(code: str) -> None:
    with pytest.raises(ProgramError):
        run(code, ScriptedIO())


def test_large_projected_layout() -> None:
    _check_large_projected_layout()


def _check_large_projected_layout() -> None:
    """Sixteen inputs, eight of them ignored, which the reader still reads."""
    from random import Random

    import esolangs

    language = esolangs.Language("Globe")
    rows = f"{Random(1847).getrandbits(256):0256b}"
    table = rows * 256
    for balance in (False, True):
        program = language.generate(table, balance=balance)
        assert isinstance(program.source, str)
        if not balance:
            assert len(program.source) == 12897
        for row in (0, 1, 42, 127, 128, 255, 65535):
            bits = list(map(int, f"{row:016b}"))
            assert program.evaluate(bits).answer == table[row]


def test_balance_seeds_the_table_through_rules() -> None:
    """The balanced program is no less square than the greedy one, and right.

    A random table at n=9 takes the table out of the header into rules.
    """
    from random import Random

    import esolangs
    from esolangs.generation.wrap import balance_score
    from esolangs.languages.globe import generator

    language = esolangs.Language("Globe")
    for table in ("0" * 31 + "1", f"{Random(0).getrandbits(512):0512b}"):
        greedy = generator._layout(table)
        balanced = language.generate(table, balance=True)
        assert balance_score(balanced.source) <= balance_score(greedy)
        n = len(table).bit_length() - 1
        for row in {*range(32), len(table) // 2, len(table) - 1} & {*range(len(table))}:
            bits = list(map(int, f"{row:0{n}b}"))
            assert balanced.evaluate(bits).answer == table[row]
    assert "\nG0A" in balanced.source


@pytest.mark.medium
def test_random_programs_match_the_model() -> None:
    """A blind model (2026-12-10) agrees on random, mutated and generated programs."""
    examples = [
        (Path(__file__).parents[1] / "globe.txt").read_text(),
        "ab A\nA0a:cd\nA0b:e\nA0:B\nB0d:d@1\nB1e:f\nB1:C\nB0:$!\nC0f:f@1\nC1:$+!"
        "\nC0:$!",
        "a A\nA0:B?\nB0:C+!\nB1:C?\nC0:$++!\nC1:$+++!",
        "a S\u2081\n-\u208b0a:b\nS\u20810:T\nT0:U\u2087\nU\u20870:$",
    ]
    corpus = [*model.programs(165023, 1500, examples), *generated("Globe", 1, 60)]
    # Control: a copy whose symbol rules ignore the odd symbols before them.
    broken = broken_copy(model, "q ^= 1", "q ^= 0")
    # The string can double each step, so the cap is small.
    kinds = match_model("Globe", model.run, corpus, 12, control=broken, slack=1)
    assert min(kinds["ok"] // 10, kinds["cap"], kinds["err"]) > 10
    assert kinds["caught"] > 100


@pytest.mark.parametrize("prefix", ["", "1", "01"])
def test_the_last_input_shows_only_by_the_byte_after_it(prefix: str) -> None:
    """The terminator is forced ([stdin_framing] terminator): without it a last
    0 and a last 1 differ only in ? uses to skip, which no step sees."""
    n = len(prefix) + 1
    program = esolangs.generate("Globe", "01" * (1 << (n - 1))).source
    runs = []
    for last in "01":
        machine = _Machine(program, ScriptedIO(prefix + last))
        seen = []
        for _ in range(3000):
            machine.step()
            here, string, counter, _skips, swap = machine.state
            seen.append((here, string, counter, swap, machine.io.getvalue()))
        runs.append(seen)
    assert runs[0] == runs[1]
    assert not runs[0][-1][-1]  # nothing printed: neither run finds its end
    assert [_output(program, prefix + last + "\n") for last in "01"] == ["0", "1"]
