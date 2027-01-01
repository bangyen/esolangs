"""Taglate through the shared API, CLI and machinery."""

import pytest

import esolangs
from esolangs import run
from tests.support.witness_tables import XOR


class TestAnswerMode:
    """The structured counterpart to the ``answer_convention`` prose."""

    def test_every_language_declares_one_of_three_modes(self) -> None:
        modes = {esolangs.describe(n).answer_mode for n in esolangs.list_languages()}
        assert modes == {"output", "termination", "dump"}

    @pytest.mark.slow
    def test_output_mode_means_the_printed_answer_is_the_table(self) -> None:
        """The classification is held to the interpreters, not just asserted."""
        wrong = []
        checked = 0
        for name in esolangs.list_languages():
            facts = esolangs.describe(name)
            if not facts.boolean_generator:
                continue
            if facts.parameterized or facts.answer_mode != "output":
                continue
            checked += 1
            program = esolangs.generate(name, XOR)
            got = "".join(
                esolangs.read_answer(
                    name,
                    run(
                        name,
                        program,
                        stdin=esolangs.encode_inputs(name, [(row >> 1) & 1, row & 1]),
                        limits=esolangs.ExecutionLimits(execution_timeout=30),
                    )
                    .unwrap()
                    .output,
                )
                for row in range(4)
            )
            if got != XOR:
                wrong.append((name, got))
        assert wrong == []
        # Most generators print their answer; an empty registry checks nothing.
        assert checked > 50


def test_odd_arities_take_no_padding() -> None:
    assert esolangs.encode_inputs("Taglate", [1, 0, 1]) == "101"
    assert esolangs.encode_inputs("Taglate", [1, 0]) == "10"
