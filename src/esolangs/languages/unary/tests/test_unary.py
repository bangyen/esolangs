"""Unary sentinel, command order and delegated Brainfuck dialect controls."""

import pytest

from esolangs.languages.unary.interpreter import _Machine, decode, run
from esolangs.languages.unary.tests.oracle_checks import _source
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import run_program
from tests.support.raises import assert_rejected_with_hint


@pytest.mark.medium
def test_wiki_echo_and_command_order(monkeypatch) -> None:
    from esolangs.languages.unary.tests.oracle_checks import check_raw_unary

    check_raw_unary()
    assert decode("0" * 108) == ",."
    assert run_program(run, "0" * 108, "Z") == "Z"
    assert run_program(run, "0" * 84) == "\x01"
    assert run_program(run, "0" * 92) == "ÿ"

    from esolangs.compressed import CompressedText
    from esolangs.languages.unary import interpreter
    from tests.support.prepared_support import check_image_reuse

    check_image_reuse(
        "Unary",
        CompressedText.from_chunks(("0" * 108,)),
        interpreter,
        "decode",
        monkeypatch,
    )


@pytest.mark.parametrize("code", ["", "0", " \n\t"])
def test_empty_decoded_program(code: str) -> None:
    assert run_program(run, code) == ""


def test_invalid_encoding(subtests: pytest.Subtests) -> None:
    for code in ["1", "O", "0x00", "0☃", "00", "0" * 16]:
        with subtests.test(code=code), pytest.raises(ValueError, match="Unary"):
            _Machine(code, ScriptedIO())


@pytest.mark.parametrize("command", ["[", "]"])
def test_unmatched_decoded_brackets(command: str) -> None:
    with pytest.raises(ValueError, match="unmatched"):
        _Machine(_source(command), ScriptedIO())


def test_byte_wrap_pointer_clamp_and_right_growth() -> None:
    assert run_program(run, _source("<+.")) == "\x01"
    assert run_program(run, _source(">+.")) == "\x01"
    assert run_program(run, _source("-+.")) == "\x00"
    assert run_program(run, _source(",."), "😀") == "\x00"


def test_loop_and_eof_rules() -> None:
    assert run_program(run, _source("-[-].")) == "\x00"
    assert run_program(run, _source("[]")) == ""
    assert run_program(run, _source("+,."), suppress_eof=False) == "\x00"


def test_input_cursor_is_in_snapshot() -> None:
    io = ScriptedIO("A")
    machine = _Machine(_source(",."), io)
    assert machine.ptr == 0
    assert machine.tape == (0,)
    assert machine.input_position() == 0
    machine.step()
    assert machine.ptr == 0
    assert machine.tape == (65,)
    assert machine.input_position() == 1
    assert machine.memory == [65]
    assert io.position() == 1
    assert machine.snapshot()[-1] == 1
    machine.step()
    assert machine.halted
    assert io.getvalue() == "A"


def test_eof_clears_a_previously_read_cell() -> None:
    assert run_program(run, _source(",,."), "A", suppress_eof=False) == "\x00"


def test_wiki_cat_stated_count_runs_and_listed_count_is_unmatched() -> None:
    # Unary/Cat program states 56623 zeros; its listing holds 55623 (,.,>]).
    assert decode("0" * 56623) == ",[.,]"
    assert run_program(run, "0" * 56623, "hi") == "hi"
    with pytest.raises(ValueError, match="unmatched"):
        _Machine("0" * 55623, ScriptedIO())


@pytest.mark.medium
def test_malformed_source_carries_a_repair_hint() -> None:
    assert_rejected_with_hint("Unary", "1", "only 0")


def test_delegation_exposes_an_immutable_state() -> None:
    machine = _Machine("0" * 10, ScriptedIO(""))
    before = machine.state
    machine.step()
    assert isinstance(before, tuple)
    assert before != machine.state
    assert before == (0, 0, (0,))


def test_output_eof_retries_the_same_instruction():
    class RefusesOnce(ScriptedIO):
        def print_char(self, value):
            if not self.getvalue():
                raise EOFError("output closed")
            super().print_char(value)

    io = RefusesOnce("")
    machine = _Machine(_source("+."), io)
    machine.step()
    before = machine.state
    with pytest.raises(EOFError, match="output closed"):
        machine.step()
    assert machine.state == before
    io.print_str("ready")
    machine.step()
    assert machine.halted
    assert io.getvalue() == "ready\x01"


def test_only_generated_zero_runs_skip_the_decode_scan(monkeypatch):
    from esolangs.compressed import CompressedText

    run = CompressedText.repeated("0", 108)
    imported = CompressedText(run.data)
    spaced = CompressedText.from_chunks(("0 " * 108,))
    illegal = CompressedText.repeated("x", 108)
    scanned = []
    chunks = CompressedText.chunks

    def watched(source):
        scanned.append(source)
        yield from chunks(source)

    monkeypatch.setattr(CompressedText, "chunks", watched)
    assert decode(run) == ",."
    assert not scanned
    assert decode(imported) == decode(spaced) == ",."
    with pytest.raises(ValueError, match="only zeros and whitespace"):
        decode(illegal)
    assert scanned == [imported, spaced, illegal]
