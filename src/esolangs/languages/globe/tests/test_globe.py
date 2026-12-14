"""Tests for the Globe interpreter, from the page (rev. 165023)."""

import pytest

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.globe.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO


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


def test_ignored_slots_can_widen_the_table_symbols() -> None:
    from esolangs import Language
    from esolangs.languages.globe.proof_formulas import workspace_terms
    from scripts.benchmark import WrittenState

    language = Language("Globe")
    template = language.generate("0101" * 4)
    peaks = []
    for row in ([0, 0, 0, 1], [0, 1, 1, 1]):
        source = language.instantiate(template, row).source
        machine = _Machine(source, ScriptedIO())
        written = WrittenState(machine.workspace_snapshot())
        while not machine.halted:
            machine.step()
            written.sample(machine.workspace_snapshot())
        peaks.append(written.bits)
    assert peaks[0] < peaks[1] == workspace_terms(4, template.source)["W"]


def test_decode_can_widen_the_live_string() -> None:
    from random import Random

    from esolangs import Language
    from esolangs.languages.globe.proof_formulas import workspace_terms
    from scripts.benchmark import WrittenState

    language = Language("Globe")
    table = f"{Random(0).getrandbits(64):064b}"
    template = language.generate(table)
    machine = _Machine(language.instantiate(template, [0] * 6).source, ScriptedIO())
    written = WrittenState(machine.workspace_snapshot())
    while not machine.halted:
        machine.step()
        written.sample(machine.workspace_snapshot())
    # The initial string costs 126 bits, its decoded symbols cost 140.
    assert written.bits == workspace_terms(6, template.source)["W"] == 149

    _check_large_projected_layout()


def _check_large_projected_layout() -> None:
    from random import Random

    import esolangs

    language = esolangs.Language("Globe")
    rows = f"{Random(1847).getrandbits(256):0256b}"
    table = rows * 256
    for balance in (False, True):
        template = language.generate(table, balance=balance)
        assert isinstance(template.source, str)
        if not balance:
            assert len(template.source) == 857
        for row in (0, 1, 42, 127, 128, 255, 65535):
            native = language.instantiate(template, list(map(int, f"{row:016b}")))
            assert esolangs.read_answer("Globe", _output(native.source)) == table[row]


@pytest.mark.medium
def test_quarter_folds_steer_every_constant_quarter(monkeypatch) -> None:
    from random import Random

    import esolangs
    from esolangs.generation.wrap import balance_score
    from esolangs.languages.globe import generator

    language = esolangs.Language("Globe")
    for n in (3, 4, 6):
        quarter = 1 << (n - 2)
        # Parity keeps every other quarter, and so both halves, live.
        live = "".join(str(i.bit_count() & 1) for i in range(3 * quarter))
        for q in range(4):
            for digit in "01":
                table = live[: q * quarter] + digit * quarter + live[q * quarter :]
                assert generator._constant_quarters(table, n) == [q]
                layout = generator._quartered(table, n, q)
                with monkeypatch.context() as patch:
                    patch.setattr(generator, "_layout", lambda *_, fixed=layout: fixed)
                    template = language.generate(table)
                for row, expected in enumerate(table):
                    bits = list(map(int, f"{row:0{n}b}"))
                    native = language.instantiate(template, bits).source
                    assert esolangs.read_answer("Globe", _output(native)) == expected
    # The race picks it from n=13: 2,410 chars against 2,648 here.
    rows = f"{Random(13).getrandbits(6144):06144b}"
    assert "\nL1Z:" in generator.globe("1" * 2048 + rows)
    # A fold can ship shorter but less square than the plain layout.
    table = "0" * 32 + "".join(str(int(i.bit_count() > 3)) for i in range(32, 64))
    folded, plain = generator._layout(table).source, generator._layout(table, 0).source
    assert len(folded) < len(plain)
    assert balance_score(plain)[0] < balance_score(folded)[0]
    balanced = language.generate(table, balance=True)
    assert balance_score(balanced.source)[0] <= balance_score(plain)[0]
    for row, expected in enumerate(table):
        native = language.instantiate(balanced, list(map(int, f"{row:06b}"))).source
        assert esolangs.read_answer("Globe", _output(native)) == expected
