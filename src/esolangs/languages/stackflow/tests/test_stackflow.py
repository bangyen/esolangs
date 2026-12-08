"""Tests for the StackFlow interpreter: the page's syntax, rules and example."""

from pathlib import Path

import pytest

from esolangs.exceptions import ProgramError
from esolangs.languages.stackflow.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO

_CYCLIC = Path(__file__).with_name("cyclic_tag.md")


def _stack(n: int, contents: str, *rules: str) -> str:
    head = f"Stack {n}"
    lines = [
        head,
        "-" * len(head),
        "",
        f"Initial contents: {contents}",
        "",
        "Rules:",
        "",
    ]
    return "\n".join(lines + [f"* {rule}" for rule in rules])


def _out(*blocks: str) -> str:
    io = ScriptedIO()
    run("\n\n".join(blocks), io)
    return io.getvalue()


def test_page_syntax_example_parses() -> None:
    # The page's Stack 1, with stacks 2 and 3 added for its targets.
    program = "\n\n".join(
        [
            _stack(
                1,
                "`A` `B` `C` `C` `B`",
                "`A`: push `A` on 1; push `D` on 2; pop 3",
                "`B`: halt",
                "`C`: push `B` on 2; pop 1",
            ),
            _stack(2, "`D`", "`B`: halt", "`D`: halt"),
            _stack(3, "`E`", "`E`: halt"),
        ]
    )
    # Stack 2 is never popped: the head `B` halts at once, printing nothing.
    io = ScriptedIO()
    run(program, io)
    assert io.getvalue() == ""


def test_pushes_onto_an_unpopped_stack_print() -> None:
    # `C` pushes `B` on 2 (printed) then pops 1 again; `B` halts.
    assert (
        _out(
            _stack(1, "`B` `C` `C`", "`B`: halt", "`C`: push `B` on 2; pop 1"),
            _stack(2, "`B`", "`B`: halt"),
        )
        == "B\nB\n"
    )


def test_symbols_may_hold_spaces_and_punctuation() -> None:
    assert (
        _out(
            _stack(
                1, "`h` `go on`", "`h`: halt", "`go on`: push `out: 1!` on 2; pop 1"
            ),
            _stack(2, "`out: 1!`", "`out: 1!`: halt"),
        )
        == "out: 1!\n"
    )


def test_comments_and_loose_whitespace_are_skipped() -> None:
    body = _stack(1, "`h` `x`", "`h`: halt", "`x`: push `o` on 2; pop 1")
    body = body.replace("* `x`", "   * `x`") + "  \n \t\n"
    assert (
        _out(
            "A comment\nthat spans lines.",
            body,
            "Stack 2\n--\nnot a definition",
            _stack(2, "`o`", "`o`: halt"),
        )
        == "o\n"
    )


def test_a_self_pushing_floor_discards_what_is_under_it() -> None:
    # `k` pushes itself back: pushing it again drops the stack below it.
    program = "\n\n".join(
        [
            _stack(
                1,
                "`k` `a` `a` `a`",
                "`k`: push `k` on 1; pop 2",
                "`a`: push `k` on 1; pop 2",
            ),
            _stack(2, "`h`", "`h`: halt"),
        ]
    )
    machine = _Machine(program, ScriptedIO())
    machine.step()
    assert machine._view()[0][0] == (0,)  # `k` alone; the two `a`s are gone


def test_page_cyclic_tag_example_runs_without_halting() -> None:
    machine = _Machine(_CYCLIC.read_text(), ScriptedIO())
    assert machine.image.output == (False,) * 5 + (True,)
    for _ in range(2000):
        machine.step()
    assert not machine.halted


@pytest.mark.parametrize(
    "program",
    [
        _stack(2, "`h`", "`h`: halt"),  # out of sequence
        _stack(1, "`x` `h`", "`h`: halt", "`x`: push `h` on 1; pop 1"),  # bad tail
        _stack(1, "`h`", "`h`: halt; pop 1"),  # halt not alone
        _stack(1, "`h` `x`", "`h`: halt", "`x`: pop 1; push `h` on 1"),  # pop not last
        _stack(1, "`h` `x`", "`h`: halt", "`x`: push `h` on 1; pop 1; "),
        _stack(
            1, "`h` `x`", "`h`: halt", "`x`: push `x` on 1; pop 1", "`x`: halt"
        ),  # two rules
        _stack(1, "`h` `x`", "`h`: halt", "`x`: push `y` on 1; pop 1"),  # unknown
        _stack(1, "`h` `x`", "`h`: halt", "`x`: pop 2"),  # no stack 2
        _stack(1, "`h` `x`", "`h`: halt", "`x`:push `h` on 1; pop 1"),
        _stack(1, "`h`", "`h`: halt").replace("Rules:\n", "Rules:"),
        "only a comment",
    ],
)
def test_programs_outside_the_rules_are_rejected(program: str) -> None:
    with pytest.raises(ProgramError):
        run(program, ScriptedIO())


def test_a_stack_mentioned_twice_is_rejected() -> None:
    with pytest.raises(ProgramError):
        run(
            "\n\n".join(
                [
                    _stack(
                        1,
                        "`h` `x`",
                        "`h`: halt",
                        "`x`: push `h` on 2; push `h` on 2; pop 1",
                    ),
                    _stack(2, "`h`", "`h`: halt"),
                ]
            ),
            ScriptedIO(),
        )


def test_mixed_input_reaches_peak_workspace() -> None:
    from esolangs import Language
    from esolangs.languages.stackflow.proof_formulas import workspace_terms
    from scripts.benchmark import WrittenState

    language = Language("StackFlow")
    template = language.generate("00100010011001011011000111110101")
    peaks = []
    for bits in ("00000", "11011", "11111"):
        source = language.instantiate(template, list(map(int, bits))).source
        machine = _Machine(source, ScriptedIO())
        written = WrittenState(machine.workspace_snapshot())
        while not machine.halted:
            machine.step()
            written.sample(machine.workspace_snapshot())
        peaks.append(written.bits)
    assert peaks == [28, 34, 31]
    assert workspace_terms(5, template.source)["W"] == max(peaks)
