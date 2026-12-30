"""Bitdeque through the shared API, CLI and machinery."""

import json
import pickle

import pytest

import esolangs
import esolangs.debugger as debugger_api
from esolangs import run, serialization
from esolangs.languages.bitdeque.tests import deque_of
from tests.support.evaluation import _evaluate


def test_provenance_reports_invalid_layout_as_template_error() -> None:
    api = esolangs.Language("Bitdeque")
    bindings = esolangs.TemplateBindings(
        setters=(("0000", "1111"), ("000000", "111111"))
    )
    malformed = esolangs.TemplateArtifact(
        "$$$$ $$$$$$", api.name, bindings, spans=((0, 4), (5, 11))
    )
    with pytest.raises(esolangs.TemplateError, match="is not the template"):
        api.instantiate(malformed, [0, 1], truth_table="0110")


class TestEveryDumpSaysWhereTheAnswerIs:
    """A dump prints the whole final state, so "where" is the question."""

    @pytest.mark.medium
    def test_bitdeques_note_is_true(self) -> None:
        """It claims the whole dump is the answer bit.  Check that, do not trust it."""
        note = str(esolangs.describe("Bitdeque").answer_convention)
        assert "that bit is the answer" in note
        template = esolangs.generate("Bitdeque", "0110")
        for combo in range(4):
            bits = [(combo >> (1 - i)) & 1 for i in range(2)]
            program = esolangs.Language("Bitdeque").instantiate(template, bits)
            dump = (
                run(
                    "Bitdeque",
                    program,
                    stdin="",
                    limits=esolangs.ExecutionLimits(execution_timeout=10),
                )
                .unwrap()
                .output
            )
            assert dump.endswith(f"\nRegister: {dump[-1]}"), dump
            dump = deque_of(dump)
            assert dump == "0110"[combo], bits
            assert len(dump) == 1, dump


@pytest.mark.parametrize("template", [False, True])
def test_text_pickle_retains_settings(template) -> None:
    settings = esolangs.Language("Bitdeque").settings()
    source = esolangs.generate("Bitdeque", "0110", settings=settings)
    if not template:
        source = esolangs.Language("Bitdeque").instantiate(source, [1, 0])
    restored = pickle.loads(pickle.dumps(source))
    assert restored.settings == settings
    assert type(restored) is type(source)
    if template:
        restored = esolangs.Language("Bitdeque").instantiate(restored, [1, 0])
    assert deque_of(run("Bitdeque", restored).unwrap().output) == "1"


def test_settings_through_explicit_template_and_override() -> None:
    settings = esolangs.Language("Bitdeque").settings()
    template = esolangs.generate("Bitdeque", "0110", settings=settings)
    assert not hasattr(template.source, "settings")
    explicit = esolangs.TemplateArtifact(
        template.source, template.language, template.bindings, spans=template.spans
    )
    filled = esolangs.Language("Bitdeque").instantiate(
        explicit, [1, 0], settings=settings
    )
    assert filled.settings is settings
    assert deque_of(run("Bitdeque", filled).unwrap().output) == "1"

    source = esolangs.generate("Brainfuck", "01")
    assert source.settings is None
    assert (
        run(
            "Brainfuck",
            source,
            stdin="1",
            settings=esolangs.Language("Brainfuck").settings(),
        )
        .unwrap()
        .output
        == "1"
    )
    filled = esolangs.Language("Bitdeque").instantiate(
        template, [1, 0], settings=esolangs.Language("Bitdeque").settings()
    )
    assert filled.settings == settings
    assert deque_of(run("Bitdeque", filled).unwrap().output) == "1"


@pytest.mark.parametrize("restored", [False, True])
def test_balanced_bitdeque_setters(restored) -> None:
    settings = esolangs.Language("Bitdeque").settings()
    table = "10010110"
    program = esolangs.generate("Bitdeque", table, balance=True, settings=settings)
    for row, expected in enumerate(table):
        source = (
            serialization.from_json(
                "Bitdeque", serialization.to_json("Bitdeque", program)
            )
            if restored
            else program
        )
        bits = tuple(map(int, format(row, "03b")))
        filled = esolangs.Language("Bitdeque").instantiate(
            source, bits, truth_table=table, settings=settings
        )
        assert (
            deque_of(run("Bitdeque", filled, settings=settings).unwrap().output)
            == expected
        )


@pytest.mark.medium
def test_filled_template_becomes_portable_text() -> None:
    source = esolangs.generate(
        "Bitdeque", "0110", settings=esolangs.Language("Bitdeque").settings()
    )
    filled = esolangs.Language("Bitdeque").instantiate(source, [1, 0])
    document = serialization.to_json("Bitdeque", filled)
    assert json.loads(document)["kind"] == "text"
    assert (
        deque_of(
            run("Bitdeque", serialization.from_json("Bitdeque", document))
            .unwrap()
            .output
        )
        == "1"
    )


def test_foreign_language_is_rejected() -> None:
    source = esolangs.generate(
        "Bitdeque", "0110", settings=esolangs.Language("Bitdeque").settings()
    )
    with pytest.raises(esolangs.ProgramError):
        serialization.to_json("Brainfuck", source)
    with pytest.raises(esolangs.ProgramError, match="program language"):
        serialization.from_json("Brainfuck", serialization.to_json("Bitdeque", source))


def test_invalid_template_fields(subtests: pytest.Subtests) -> None:
    for field, value in [
        ("char", 1),
        ("char", "$$"),
        ("setters", None),
        ("setters", [["x"]]),
        ("setters", [["x", "yy"]]),
        ("setters", []),
    ]:
        with subtests.test(field=field, value=value):
            document = json.loads(
                serialization.to_json("Bitdeque", esolangs.generate("Bitdeque", "0110"))
            )
            document[field] = value
            with pytest.raises(esolangs.ProgramError):
                serialization.from_json("Bitdeque", json.dumps(document))


@pytest.mark.medium
def test_bound_language_round_trip() -> None:
    language = esolangs.Language("Bitdeque")
    source = language.generate(
        "0110", settings=esolangs.Language("Bitdeque").settings()
    )
    document = language.to_json(source)
    restored = language.from_json(document)
    assert _evaluate(language.name, restored, inputs=2) == "0110"
    filled = language.instantiate(source, [1, 0])
    document = language.to_json(
        filled, settings=esolangs.Language("Bitdeque").settings()
    )
    assert deque_of(language.run(language.from_json(document)).unwrap().output) == "1"


class TestBitdeque:
    def test_cursor_deque_and_register(self) -> None:
        vm = debugger_api.make_vm("Bitdeque", "PUSH INVERT")
        assert (vm.ip, vm.memory, vm.stack) == (0, [], [0])
        vm.step()  # PUSH appends the register
        assert (vm.ip, vm.memory) == (1, [0])
        vm.step()  # INVERT flips the register
        assert vm.stack == [1]
        assert vm.halted
        assert vm.output == ""  # the deque is not rendered until the next step
        vm.step()  # the post-halt step renders it, as run's own last step does
        assert deque_of(vm.output) == "0"
        vm.step()  # and rendering happens once, not once per step past the halt
        assert deque_of(vm.output) == "0"
