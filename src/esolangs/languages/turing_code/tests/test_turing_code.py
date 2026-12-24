"""Tests for the Turing Code interpreter, from the page (rev. 204341)."""

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.turing_code.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO

_COUNTER = "A{0,1,R,Back|1,0,L,B|2,2,L,A}\nB{1,0,L,B|0,1,R,Back}\n"
_COUNTER += "Back{1,1,R,Back|0,0,R,Back|2,2,Z,A}\n"


def _output(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_the_halting_binary_counter_carries_into_the_three() -> None:
    # The page's "Binary counter (halting)": -[...] ends at -1, so the
    # counter fills -6..-2, carries into the 3 at -7 and halts there.
    code = "!!DTM\nset tape [2]\nset tape -[3,0,0,0,0,0,2]\nset state A\n\n"
    assert _output(code + _COUNTER) == "[3,0,0,0,0,0,2,2]"


def test_the_binary_counter_counts() -> None:
    # The page's non-halting counter: after a while cells -1, -2, ... hold
    # a binary count, and it never halts.
    machine = _Machine("!!DTM\nset tape [2]\nset state A\n" + _COUNTER, ScriptedIO())
    for _ in range(2000):
        machine.step()
    assert not machine.halted
    assert machine.tape[0] == 2
    assert set(machine.memory) <= {0, 1, 2}


def test_trimming_removes_number_zeros_only() -> None:
    code = '!!DTM\nset tape [0,"0",0,1,0]\nset state A\nA{0,0,R,A}'
    assert _output(code) == '["0",0,1]'
    assert _output("!!DTM\nset tape [0,0]\nset state A") == "[]"


def test_numbers_and_strings_compare_strictly() -> None:
    code = '!!DTM\nset tape ["1"]\nset state A\nA{1,7,Z,H|"1","s",Z,H}'
    assert _output(code) == '["s"]'


def test_an_undefined_state_halts_after_its_move() -> None:
    assert _output("!!DTM\nset tape [1]\nset state A\nA{1,2,R,Gone}") == "[2]"


def test_no_matching_rule_halts() -> None:
    assert _output("!!DTM\nset tape [5]\nset state A\nA{1,2,R,A}") == "[5]"


def test_comments_and_escapes() -> None:
    code = '!!DTM\n# a comment {\n(*a\nblock*)set tape ["a\\"b#"]\n'
    code += "set state _x9\n_x9{}"
    assert _output(code) == '["a\\"b#"]'


def test_malformed_programs_raise(subtests: pytest.Subtests) -> None:
    for code in [
        "",
        "set state A",
        "!!NDTM\nset state A",
        "!!RTM\nset state A",
        "!!DTM\n!!DTM\nset state A",
        "!!DTM",
        "!!DTM\nset state A\nset state B",
        "!!DTM\nset tape [1]\nset tape [2]\nset state A",
        "!!DTM\nset state A\nA {0,1,R,A}",
        "!!DTM\nset state A\nA{0,1,R,A|0,2,L,A}",
        "!!DTM\nset state A\nA{0,1,R,A}\nA{1,1,R,A}",
        "!!DTM\nset state A\nA{0,1,X,A}",
        "!!DTM\nset state 9A",
        "!!DTM\nset tape [1.5]\nset state A",
        "!!DTM\nset tape [-1]\nset state A",
        '!!DTM\nset tape ["a]\nset state A',
        "!!DTM\n(* open\nset state A",
        "!!DTM\nset state A\nA{0,1,R,A",
    ]:
        with subtests.test(code=code), pytest.raises(ProgramError):
            run(code, ScriptedIO())


def test_decode_widens_the_live_tape(monkeypatch: pytest.MonkeyPatch) -> None:
    from random import Random

    from esolangs import Language
    from esolangs.languages.turing_code import generator
    from scripts.benchmark import WrittenState

    # A walk answers this table in fewer characters; the decode is the subject.
    monkeypatch.setattr(generator, "_walks", lambda *_, **__: iter(()))
    language = Language("Turing Code")
    table = f"{Random(5).getrandbits(128):0128b}"
    template = language.generate(table)
    source = language.instantiate(template, [1] * 7).source
    machine = _Machine(source, ScriptedIO())
    written = WrittenState(machine.workspace_snapshot())
    while not machine.halted:
        machine.step()
        written.sample(machine.workspace_snapshot())
    # Mid-decode, the live tape costs one more bit than its initial contents.
    assert written.bits == 579

    _check_large_projected_layout()


def test_four_row_blocks_can_win_after_a_pair_tie(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from esolangs import Language
    from esolangs.languages.turing_code import generator

    # A six-state walk answers this table in 234 chars; the blocks are the subject.
    monkeypatch.setattr(generator, "_walks", lambda *_, **__: iter(()))

    # All four pair types make the first packing tie at 441 chars.
    # Two four-row masks still save sixteen characters at the next depth.
    table = "".join(
        str(((5, 6)[suffix.bit_count() % 2] >> bit) & 1)
        for bit in range(4)
        for suffix in range(16)
    )
    language = Language("Turing Code")
    template = language.generate(table)
    assert len(template.source) == 425
    for row, expected in enumerate(table):
        io = ScriptedIO()
        source = language.instantiate(template, list(map(int, f"{row:06b}"))).source
        run(source, io)
        assert io.getvalue().strip() == ("[1]" if expected == "1" else "[]")


def _check_large_projected_layout() -> None:
    from random import Random

    import esolangs

    language = esolangs.Language("Turing Code")
    rows = f"{Random(1847).getrandbits(256):0256b}"
    table = rows * 256
    for balance in (False, True):
        template = language.generate(table, balance=balance)
        assert isinstance(template.source, str)
        if not balance:
            assert len(template.source) == 1672
        for row in (0, 1, 42, 127, 128, 255, 65535):
            native = language.instantiate(template, list(map(int, f"{row:016b}")))
            assert (
                esolangs.read_answer("Turing Code", _output(native.source))
                == table[row]
            )


def test_balanced_states_show_their_blocks() -> None:
    """Rules stay whole and indented; a ``}`` opens a line or stands inside one."""
    import re
    from random import Random

    import esolangs

    for bits in (2, 4, 6):
        table = f"{Random(bits).getrandbits(1 << bits):0{1 << bits}b}"
        source = esolangs.generate("Turing Code", table, balance=True).source
        assert isinstance(source, str)
        lines = source.split("\n")
        assert lines[-1] == "}"
        assert not any(line.endswith((" ", "}")) for line in lines[:-1])
        inside = False
        for line in lines:
            assert line.startswith(" ") == (inside and line[0] != "}")
            if "{" in line or "}" in line:
                inside = line.rfind("{") > line.rfind("}")
        rule = r"[^,|{}]+,[^,|{}]+,[RLZ],\w+"
        for body in re.findall(r"\{([^}]*)\}", source):
            for unit in body.split("|"):
                assert re.fullmatch(rule, unit.strip())
